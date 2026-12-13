"""Configure and initialize the local DuckDB OLAP database for FinOpsFlow.

Creates logical schemas (`raw`, `focus`, `marts`) so raw vendor billing
tables, standardized FOCUS 1.0 tables, and dbt analytics models live cleanly
inside a single high-speed columnar database.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import duckdb


DEFAULT_DB_PATH = Path("data/finops.duckdb")
SCHEMAS = ("raw", "focus", "marts")


def get_connection(db_path: Path = DEFAULT_DB_PATH, threads: int = 4) -> duckdb.DuckDBPyConnection:
    """Open a DuckDB connection tuned for analytical Parquet workloads."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = duckdb.connect(str(db_path))
    conn.execute(f"PRAGMA threads={threads}")
    conn.execute("PRAGMA enable_object_cache=true")
    return conn


def initialize_schemas(conn: duckdb.DuckDBPyConnection) -> None:
    """Create the core FinOpsFlow schemas if they do not already exist."""
    for schema in SCHEMAS:
        conn.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")


def setup_database(db_path: Path = DEFAULT_DB_PATH, threads: int = 4) -> Path:
    """Initialize the DuckDB file and required schemas, then close cleanly."""
    conn = get_connection(db_path=db_path, threads=threads)
    try:
        initialize_schemas(conn)
    finally:
        conn.close()
    return db_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Initialize FinOpsFlow DuckDB OLAP database.")
    parser.add_argument(
        "--db-path",
        type=Path,
        default=DEFAULT_DB_PATH,
        help="Path to the DuckDB database file (default: data/finops.duckdb).",
    )
    parser.add_argument(
        "--threads",
        type=int,
        default=4,
        help="Number of worker threads for DuckDB (default: 4).",
    )
    args = parser.parse_args()

    initialized_path = setup_database(db_path=args.db_path, threads=args.threads)
    print(f"Initialized DuckDB OLAP database at: {initialized_path}")
    print(f"Ready schemas: {', '.join(SCHEMAS)}")


if __name__ == "__main__":
    main()
