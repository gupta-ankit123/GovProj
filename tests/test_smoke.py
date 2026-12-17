"""Smoke tests for the scaffold: package imports, config, and the CLI."""

from __future__ import annotations

from typer.testing import CliRunner

from govproj import __version__
from govproj.cli import app
from govproj.config import PATHS, SETTINGS

runner = CliRunner()


def test_version_is_set() -> None:
    assert __version__
    assert __version__.count(".") == 2


def test_paths_are_under_root() -> None:
    assert PATHS.duckdb_path.is_relative_to(PATHS.root)
    assert PATHS.site_output.is_relative_to(PATHS.root)
    assert PATHS.fixtures == PATHS.data / "fixtures"


def test_use_fixtures_without_key() -> None:
    # With no API key and not offline, the pipeline should fall back to fixtures.
    if not SETTINGS.has_api_key:
        assert SETTINGS.use_fixtures


def test_cli_version() -> None:
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert "govproj" in result.stdout


def test_cli_info_runs() -> None:
    result = runner.invoke(app, ["info"])
    assert result.exit_code == 0
    assert "configuration" in result.stdout.lower()
