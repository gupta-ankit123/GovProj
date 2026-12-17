# Contributing to GovProj

## Setup

```bash
make install          # creates .venv and installs the package with dev + dbt extras
cp .env.example .env  # optional: add a data.gov.in API key for live data
pre-commit install    # optional: run ruff + hygiene checks on commit
govproj info          # sanity check
```

## Development loop

1. Branch from the latest stacked branch (or `main` once merged).
2. Make the change following the conventions in [CLAUDE.md](CLAUDE.md).
3. `make lint && make test` — both must pass.
4. `govproj run-all` with `GOVPROJ_OFFLINE=1` must still produce
   `site/output/index.html` (this is what CI gates on).
5. Open a PR; keep diffs focused on one pipeline layer where possible.

## Adding a new dataset

1. Register it in `src/govproj/datasets.py` (title, source, url, fixture file).
2. Add a synthetic fixture under `data/fixtures/`.
3. Add a dbt `staging/` model (silver) and extend/add a `marts/` model (gold).
4. Add dbt tests + a reconciliation test so totals tie out.
5. Surface it in the site generator if it should be public.

## Principles

- Keep layers honest: bronze raw, silver clean, gold analytics-ready.
- Preserve source traceability (`_source_url`, `_source_file`, `_ingested_at`).
- Never present sample/fixture data as official government figures.
