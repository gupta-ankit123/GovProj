"""Bronze loader: land acquired CSVs into DuckDB, raw and fully traceable.

Bronze is deliberately *raw*: every column is loaded as text (no type inference,
no cleaning), exactly as the source delivered it. We only *add* traceability
metadata columns so any downstream figure can be traced to its archived evidence:

    _source_url, _source_file, _source_sha256, _ingested_at

Cleaning and typing happen later, in the dbt silver layer.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import UTC, datetime

from govproj.config import PATHS
from govproj.datasets import DATASETS, DatasetSpec
from govproj.lakehouse import BRONZE_SCHEMA, connect, ensure_schema, safe_identifier, table_rowcount
from govproj.sources.base import read_manifest

log = logging.getLogger("govproj.bronze")


@dataclass(frozen=True)
class BronzeLoad:
    dataset_key: str
    rows: int
    source_file: str


def _latest_manifest_entry(dataset_key: str) -> dict | None:
    """The most recent acquisition record for a dataset, or None."""
    matches = [m for m in read_manifest() if m["dataset_key"] == dataset_key]
    return matches[-1] if matches else None


def load_dataset(con, dataset: DatasetSpec) -> BronzeLoad:
    entry = _latest_manifest_entry(dataset.key)
    if entry is None:
        raise RuntimeError(
            f"No acquisition record for {dataset.key}. Run `govproj acquire` first."
        )

    table = safe_identifier(dataset.key)
    source_path = entry["local_path"]  # the archived evidence copy
    ingested_at = datetime.now(UTC).isoformat()

    con.execute(
        f"""
        CREATE OR REPLACE TABLE {BRONZE_SCHEMA}.{table} AS
        SELECT
            *,
            ?  AS _source_url,
            ?  AS _source_file,
            ?  AS _source_sha256,
            ?::TIMESTAMP AS _ingested_at
        FROM read_csv(?, all_varchar = true, header = true, sample_size = -1)
        """,
        [entry["source_url"], source_path, entry["sha256"], ingested_at, source_path],
    )
    rows = table_rowcount(con, BRONZE_SCHEMA, dataset.key)
    log.info("bronze.%s <- %d rows", dataset.key, rows)
    return BronzeLoad(dataset.key, rows, source_path)


def load_all() -> list[BronzeLoad]:
    PATHS.ensure()
    results: list[BronzeLoad] = []
    with connect() as con:
        ensure_schema(con, BRONZE_SCHEMA)
        for dataset in DATASETS:
            results.append(load_dataset(con, dataset))
    return results
