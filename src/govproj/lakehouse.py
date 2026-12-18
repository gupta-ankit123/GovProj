"""DuckDB lakehouse helpers.

DuckDB is our open-source stand-in for the Fabric Lakehouse/Warehouse: a single
embedded file (`warehouse/govproj.duckdb`) holds the bronze/silver/gold schemas.
dbt (dbt-duckdb) reads and writes the same file.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import duckdb

from govproj.config import PATHS

_IDENT = re.compile(r"^[a-z_][a-z0-9_]*$")

BRONZE_SCHEMA = "bronze"


def safe_identifier(name: str) -> str:
    """Guard against SQL injection via table names from the registry."""
    if not _IDENT.match(name):
        raise ValueError(f"Unsafe SQL identifier: {name!r}")
    return name


@contextmanager
def connect(read_only: bool = False, db_path: Path | None = None) -> Iterator[duckdb.DuckDBPyConnection]:
    """Open the lakehouse, yielding a connection and always closing it."""
    path = db_path or PATHS.duckdb_path
    path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(path), read_only=read_only)
    try:
        yield con
    finally:
        con.close()


def ensure_schema(con: duckdb.DuckDBPyConnection, schema: str) -> None:
    con.execute(f"CREATE SCHEMA IF NOT EXISTS {safe_identifier(schema)}")


def table_rowcount(con: duckdb.DuckDBPyConnection, schema: str, table: str) -> int:
    schema = safe_identifier(schema)
    table = safe_identifier(table)
    return con.execute(f"SELECT count(*) FROM {schema}.{table}").fetchone()[0]


def list_tables(con: duckdb.DuckDBPyConnection, schema: str) -> list[str]:
    rows = con.execute(
        "SELECT table_name FROM information_schema.tables WHERE table_schema = ? ORDER BY table_name",
        [schema],
    ).fetchall()
    return [r[0] for r in rows]
