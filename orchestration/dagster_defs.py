"""OPTIONAL Dagster wrapper around the GovProj pipeline.

Dagster conflicts with dbt's protobuf pin, so it lives in its own environment and
is NOT installed or tested by CI. It reuses the exact step functions from
``govproj.pipeline`` so there is no duplicated pipeline logic.

Setup (separate venv):

    python3 -m venv .venv-dagster
    .venv-dagster/bin/pip install -r requirements-dagster.txt -e .
    DAGSTER_HOME=$PWD/.dagster .venv-dagster/bin/dagster dev -f orchestration/dagster_defs.py

Note: the `transform` asset shells out to dbt, so install dbt-duckdb in this env
too (it is included via `-e .[transform]`) or ensure `dbt` is on PATH.
"""

from __future__ import annotations

from dagster import AssetExecutionContext, Definitions, asset

from govproj import pipeline


@asset
def raw_sources(context: AssetExecutionContext):
    acquired = pipeline.step_acquire()
    context.log.info("acquired %d sources", len(acquired))
    return len(acquired)


@asset(deps=[raw_sources])
def bronze_tables(context: AssetExecutionContext):
    loads = pipeline.step_bronze()
    context.log.info("loaded %d bronze tables", len(loads))
    return len(loads)


@asset(deps=[bronze_tables])
def dbt_models(context: AssetExecutionContext):
    pipeline.step_transform()
    context.log.info("dbt build complete")
    return "ok"


@asset(deps=[dbt_models])
def website(context: AssetExecutionContext):
    out = pipeline.step_site()
    context.log.info("site generated at %s", out)
    return out


defs = Definitions(assets=[raw_sources, bronze_tables, dbt_models, website])
