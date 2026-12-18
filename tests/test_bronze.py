"""Tests for the DuckDB bronze loader."""

from __future__ import annotations

import pytest

from govproj.acquire import acquire_all
from govproj.bronze import load_dataset
from govproj.config import Settings
from govproj.datasets import DATASETS, get_dataset
from govproj.lakehouse import (
    BRONZE_SCHEMA,
    connect,
    ensure_schema,
    safe_identifier,
    table_rowcount,
)


def _build_bronze(db_path):
    acquire_all(Settings(datagovin_api_key="", offline=True))
    with connect(db_path=db_path) as con:
        ensure_schema(con, BRONZE_SCHEMA)
        for d in DATASETS:
            load_dataset(con, d)


def test_safe_identifier_rejects_injection() -> None:
    with pytest.raises(ValueError):
        safe_identifier("x; drop table y")


def test_bronze_has_metadata_and_is_raw(tmp_path) -> None:
    db = tmp_path / "t.duckdb"
    _build_bronze(db)
    with connect(read_only=True, db_path=db) as con:
        cols = [
            r[0]
            for r in con.execute(
                "SELECT column_name FROM information_schema.columns "
                "WHERE table_schema='bronze' AND table_name='ministry_allocations'"
            ).fetchall()
        ]
        # traceability metadata is present on every bronze table
        for meta in ("_source_url", "_source_file", "_source_sha256", "_ingested_at"):
            assert meta in cols

        # bronze is RAW: messy source values are preserved verbatim
        commas = con.execute(
            "SELECT count(*) FROM bronze.ministry_allocations WHERE budget_estimate_cr LIKE '%,%'"
        ).fetchone()[0]
        assert commas > 0  # Indian-comma amounts still present (not yet cleaned)

        # the duplicate row injected into the fixture survives into bronze
        assert table_rowcount(con, "bronze", "ministry_allocations") == 51


def test_bronze_rowcounts_match_registry(tmp_path) -> None:
    db = tmp_path / "t.duckdb"
    _build_bronze(db)
    with connect(read_only=True, db_path=db) as con:
        for d in DATASETS:
            assert table_rowcount(con, "bronze", d.key) > 0
    # sanity: registry lookups work
    assert get_dataset("scheme_outlays").source_name == "OpenBudgetsIndia"
