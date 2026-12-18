# GovProj — "Where India's Money Goes" 🇮🇳

An **open-source, zero-licence-cost clone** of a Microsoft-Fabric government-data
platform, rebuilt entirely on free tools. It acquires messy Indian government
**budget & public-spending** data, lands it in a local **lakehouse**, models it
with **SQL**, and generates a **static public website** — with click-through
source traceability so every published figure links back to its origin.

> Inspired by the Microsoft Fabric "I ❤️ Gov" project (Australian government data
> on an F2 capacity). This rebuild swaps every paid Fabric/Azure component for a
> free, open-source equivalent that runs on your laptop.

## Fabric → open-source mapping

| Fabric / Azure component      | Open-source replacement in GovProj          |
| ----------------------------- | -------------------------------------------- |
| Python acquisition notebooks  | `govproj` Python package + Typer CLI         |
| Lakehouse (Delta tables)      | **DuckDB** + Parquet (`data/bronze`)         |
| Warehouse (T-SQL modelling)   | **dbt** (dbt-duckdb) staging + mart models   |
| Fabric pipelines / notebook   | **Dagster** assets (orchestration + waits)   |
| Power BI                      | **Metabase** (interactive) + generated site  |
| Azure static website          | **Static HTML** → GitHub Pages (free)        |
| OneLake shortcuts / evidence  | Archived source files + provenance manifest  |
| Key Vault                     | `.env` + environment variables               |

## The medallion pipeline

```
 sources/            ingest/bronze       dbt (silver→gold)        site/
 data.gov.in  ──►  DuckDB bronze   ──►  staging + marts    ──►  static website
 OpenBudgets        (raw + evidence)     (clean, tested SQL)      + Metabase
      │                                                              │
      └──────────── archived source files + manifest (traceability)─┘
                       all wired together by Dagster
```

- **Bronze** — raw pulls landed verbatim, with `_source_url`, `_source_file`,
  `_ingested_at` columns and the original file archived for evidence.
- **Silver** — cleaned, typed, de-duplicated, conformed dimensions
  (ministry, scheme, financial year).
- **Gold** — analytics marts that answer real questions: spend by ministry,
  top schemes, year-on-year change, capital vs revenue split.

## Quick start

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env            # add a data.gov.in API key when you have one
govproj run-all                 # acquire → bronze → dbt → generate site
open site/output/index.html     # the generated public website
```

No API key? The pipeline ships with **clearly-labelled synthetic sample data**
under `data/fixtures/`, so `govproj run-all` works fully offline out of the box.

## Orchestration, BI & publishing

- **Orchestration** — `govproj run-all` runs the DAG (acquire → bronze → transform
  → site) through a tiny built-in orchestrator with per-step status, timing and a
  `wait_for` visibility gate. One optional [Dagster](orchestration/dagster_defs.py)
  wrapper reuses the same steps for a UI (its own env — see `requirements-dagster.txt`).
- **Interactive BI (optional)** — `docker compose up -d metabase` starts Metabase
  pointed at the DuckDB lakehouse (needs the community DuckDB driver; see
  `docker-compose.yml`). The generated site is the primary, zero-infra output.
- **Publishing** — push to `main` and the [Pages workflow](.github/workflows/pages.yml)
  builds the site and deploys it to GitHub Pages for free (the open-source
  equivalent of the reference project's Azure static website).

## Repository layout

```
src/govproj/     acquisition, lakehouse, bronze loader, dbt runner, site
                 generator, orchestrator (pipeline.py) and the Typer CLI
dbt/             dbt project: staging (silver) + marts (gold) + tests
orchestration/   optional Dagster wrapper around the same pipeline steps
data/fixtures/   synthetic sample budget data (NOT official figures)
tools/           deterministic synthetic-fixtures generator
tests/           pytest suite: sources, bronze, site, orchestration
docker-compose.yml   optional Metabase for interactive exploration
```

## Data & licensing

Real data is sourced under the **Government Open Data License – India (GODL)**.
The bundled `data/fixtures/` data is **synthetic and illustrative only** — it
exists to make the pipeline runnable and must never be cited as official.

## License

MIT — see [LICENSE](LICENSE).
