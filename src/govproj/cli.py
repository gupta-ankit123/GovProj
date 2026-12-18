"""GovProj command-line interface.

One entrypoint (`govproj`) drives the whole workflow, mirroring the reference
project's "one notebook triggers everything" idea. Commands are added by each
layer of the pipeline:

    govproj info            show config, paths and run mode
    govproj acquire         download/refresh source data -> bronze landing  (PR: sources)
    govproj load-bronze     load landed files into the DuckDB lakehouse      (PR: bronze)
    govproj transform       run dbt silver + gold models                     (PR: dbt)
    govproj generate-site   build the static public website                  (PR: site)
    govproj run-all         acquire -> bronze -> transform -> site           (PR: orchestration)
"""

from __future__ import annotations

import typer
from rich.console import Console
from rich.table import Table

from govproj import __version__
from govproj.config import PATHS, SETTINGS

app = typer.Typer(
    add_completion=False,
    no_args_is_help=True,
    help="Open-source Indian government budget lakehouse + static site.",
)
console = Console()


def _version_callback(value: bool) -> None:
    if value:
        console.print(f"govproj {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    _version: bool = typer.Option(
        False, "--version", callback=_version_callback, is_eager=True, help="Show version and exit."
    ),
) -> None:
    """GovProj CLI."""


@app.command()
def info() -> None:
    """Show the resolved configuration, paths and current run mode."""
    table = Table(title="GovProj configuration", show_header=True, header_style="bold cyan")
    table.add_column("Setting")
    table.add_column("Value", overflow="fold")

    table.add_row("version", __version__)
    table.add_row("project root", str(PATHS.root))
    table.add_row("duckdb lakehouse", str(PATHS.duckdb_path))
    table.add_row("dbt project", str(PATHS.dbt_dir))
    table.add_row("site output", str(PATHS.site_output))
    table.add_row("archive / evidence", str(PATHS.archive))
    table.add_row("data.gov.in API key", "set" if SETTINGS.has_api_key else "[yellow]not set[/yellow]")
    table.add_row("offline mode", str(SETTINGS.offline))
    mode = "[yellow]fixtures (sample data)[/yellow]" if SETTINGS.use_fixtures else "[green]live sources[/green]"
    table.add_row("effective run mode", mode)

    console.print(table)
    if SETTINGS.use_fixtures:
        console.print(
            "\n[dim]No live data source configured -> the pipeline will use the "
            "synthetic sample data in data/fixtures/. Set DATAGOVIN_API_KEY in .env "
            "to pull real data.[/dim]"
        )


@app.command()
def acquire() -> None:
    """Download/refresh every registered dataset into the bronze landing area."""
    import logging

    from govproj.acquire import acquire_all

    logging.basicConfig(level=logging.INFO, format="%(message)s")
    results = acquire_all()

    table = Table(title="Acquired sources", header_style="bold cyan")
    table.add_column("dataset")
    table.add_column("mode")
    table.add_column("bytes", justify="right")
    table.add_column("source")
    for r in results:
        colour = "green" if r.mode == "live" else "yellow"
        table.add_row(r.dataset_key, f"[{colour}]{r.mode}[/{colour}]", str(r.num_bytes), r.source_name)
    console.print(table)
    console.print(f"[dim]Provenance recorded in {PATHS.manifest_path}[/dim]")


@app.command("load-bronze")
def load_bronze() -> None:
    """Load the most recently acquired files into the DuckDB bronze schema (raw)."""
    import logging

    from govproj.bronze import load_all

    logging.basicConfig(level=logging.INFO, format="%(message)s")
    results = load_all()

    table = Table(title="Bronze lakehouse", header_style="bold cyan")
    table.add_column("table")
    table.add_column("rows", justify="right")
    for r in results:
        table.add_row(f"bronze.{r.dataset_key}", str(r.rows))
    console.print(table)
    console.print(f"[dim]Lakehouse: {PATHS.duckdb_path}[/dim]")


@app.command()
def transform(
    select: str = typer.Option(None, "--select", "-s", help="Optional dbt selection, e.g. 'staging'."),
) -> None:
    """Run the dbt silver + gold models and their tests (dbt build)."""
    from govproj.transform import build

    console.print("[cyan]Running dbt build (seed -> run -> test)...[/cyan]")
    build(select=select)
    console.print("[green]dbt build complete.[/green]")


@app.command("generate-site")
def generate_site() -> None:
    """Generate the static public website from the gold marts."""
    from govproj.site.generate import generate

    out = generate()
    console.print(f"[green]Site generated:[/green] {out / 'index.html'}")


@app.command("run-all")
def run_all() -> None:
    """Full pipeline: acquire -> load-bronze -> transform -> generate-site."""
    import logging

    from govproj.pipeline import build_pipeline

    logging.basicConfig(level=logging.INFO, format="%(message)s")
    pipeline = build_pipeline()

    def on_event(name: str, phase: str) -> None:
        if phase == "start":
            console.rule(f"[bold]{name}")

    results = pipeline.run(on_event=on_event)

    table = Table(title="Pipeline run", header_style="bold cyan")
    table.add_column("step")
    table.add_column("status")
    table.add_column("seconds", justify="right")
    table.add_column("detail")
    for r in results:
        colour = {"ok": "green", "failed": "red", "skipped": "yellow"}[r.status]
        table.add_row(r.name, f"[{colour}]{r.status}[/{colour}]", f"{r.seconds:.2f}", r.detail)
    console.print(table)

    if any(r.status == "failed" for r in results):
        raise typer.Exit(code=1)
    console.print(f"[green]Open[/green] [cyan]{PATHS.site_output / 'index.html'}[/cyan]")


if __name__ == "__main__":
    app()
