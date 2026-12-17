# CLAUDE.md — working agreement for AI agents on GovProj

This file orients Claude Code (and any AI agent) working in this repo. The project
is deliberately **code-first** so agents can extend it safely by following
established patterns, with tests and docs keeping changes reliable.

## What this project is

An open-source clone of a Microsoft Fabric government-data platform, rebuilt on
free tools. It turns messy Indian government **budget / public-spending** data
into a **static public website** ("Where India's Money Goes"), with click-through
source traceability. See `README.md` for the full Fabric→open-source mapping.

Pipeline (medallion): `sources → DuckDB bronze → dbt silver/gold → static site`,
orchestrated by a lightweight runner (and optionally Dagster).

## Environment & commands

- Python **venv at `.venv`**. Set it up with `make install` (installs `.[transform,dev]`).
- dbt and the app share `.venv`. **Dagster does NOT** — it conflicts with dbt's
  `protobuf<7` pin, so it lives in a separate env (`requirements-dagster.txt`).
  Never add `dagster` to the main venv or to `pyproject.toml` dependencies.
- Key commands (also in the `Makefile`):
  - `govproj info` — show config and whether it will run live or on fixtures.
  - `govproj run-all` — full pipeline end to end.
  - `make test` / `make lint` — pytest and ruff.
- The pipeline must **always run offline on `data/fixtures/`** when no
  `DATAGOVIN_API_KEY` is set. CI runs exactly this (`GOVPROJ_OFFLINE=1`). Do not
  introduce a hard dependency on the network or on secrets in the default path.

## Conventions

- All paths come from `govproj.config.PATHS`; all knobs from `SETTINGS`. Never
  hard-code a path or read `os.getenv` outside `config.py`.
- **Traceability is a feature, not a nicety.** Every bronze table carries
  `_source_url`, `_source_file`, `_ingested_at`. Every acquired file is archived
  and recorded in `data/archive/manifest.jsonl`. Keep this invariant.
- Bronze = raw (no cleaning). Silver (dbt `staging/`) = clean/typed/deduped.
  Gold (dbt `marts/`) = analytics tables the website reads. Don't skip layers.
- dbt models get tests (`not_null`, `unique`, `relationships`, `accepted_values`).
  Add a **reconciliation test** when you add a mart (totals must tie out).

## Data integrity (important)

- `data/fixtures/` is **synthetic, illustrative sample data — NOT official figures.**
  Never present it, or anything derived from it, as real government data. The
  generated site must keep its provenance banner. When wiring real sources, cite
  the GODL-India licence and link the original document.

## Secrets

- Never commit `.env`, API keys, or tokens. `detect-private-key` runs in
  pre-commit. Keys belong only in `.env` (git-ignored) / environment variables.

## Notes for the human (Ankit)

- Work is delivered as **stacked PRs** (`feat/01-…` → `feat/07-…`); merge them in
  order. See the morning report (`reports/`) for the PR list and status.
- Model usage: use a smaller/cheaper model for mechanical edits and a stronger
  model for architecture/review; this repo's patterns are simple enough that most
  routine changes don't need the largest model.
