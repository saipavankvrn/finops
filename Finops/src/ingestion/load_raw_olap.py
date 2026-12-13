"""Load raw AWS CUR and Azure billing Parquet files into DuckDB OLAP tables."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
import time

from src.olap.db_setup import DEFAULT_DB_PATH, get_connection, initialize_schemas


@dataclass(frozen=True)
class IngestionStats:
    """Summary metrics produced after loading a raw provider Parquet file."""

    table_name: str
    row_count: int
    total_cost: float
    elapsed_ms: float


def load_parquet_table(
    conn,
    parquet_path: Path,
    table_name: str,
    cost_column: str,
) -> IngestionStats:
    """Load a Parquet file into DuckDB using native vectorized Parquet scan."""
    if not parquet_path.exists():
        raise FileNotFoundError(
            f"Parquet file not found: {parquet_path}. "
            "Run `python -m src.ingestion.generate_mock_billing` first."
        )

    start = time.perf_counter()
    resolved_path = parquet_path.resolve().as_posix().replace("'", "''")
    conn.execute(
        f"CREATE OR REPLACE TABLE {table_name} AS SELECT * FROM read_parquet('{resolved_path}')"
    )
    row_count, total_cost = conn.execute(
        f'SELECT COUNT(*), COALESCE(SUM("{cost_column}"), 0.0) FROM {table_name}'
    ).fetchone()
    elapsed_ms = (time.perf_counter() - start) * 1000.0

    return IngestionStats(
        table_name=table_name,
        row_count=int(row_count),
        total_cost=float(total_cost),
        elapsed_ms=elapsed_ms,
    )


def ingest_raw_billing(
    raw_dir: Path = Path("data/raw"),
    db_path: Path = DEFAULT_DB_PATH,
) -> list[IngestionStats]:
    """Ingest AWS CUR and Azure billing Parquet files into DuckDB `raw` schema."""
    sources = [
        (raw_dir / "aws_cur.parquet", "raw.aws_cur", "lineItem/UnblendedCost"),
        (raw_dir / "azure_billing.parquet", "raw.azure_billing", "CostInBillingCurrency"),
    ]

    conn = get_connection(db_path=db_path)
    try:
        initialize_schemas(conn)
        results = [
            load_parquet_table(conn, path, table, cost_col)
            for path, table, cost_col in sources
        ]

        print("\nTop AWS Services (raw.aws_cur):")
        for svc, cost in conn.execute(
            """
            SELECT "product/servicecode", ROUND(SUM("lineItem/UnblendedCost"), 2) AS spend
            FROM raw.aws_cur
            GROUP BY 1
            ORDER BY 2 DESC
            """
        ).fetchall():
            print(f"  {svc:<28} ${cost:>14,.2f}")

        print("\nTop Azure Services (raw.azure_billing):")
        for svc, cost in conn.execute(
            """
            SELECT MeterCategory, ROUND(SUM(CostInBillingCurrency), 2) AS spend
            FROM raw.azure_billing
            GROUP BY 1
            ORDER BY 2 DESC
            """
        ).fetchall():
            print(f"  {svc:<28} ${cost:>14,.2f}")

        return results
    finally:
        conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Load raw AWS and Azure Parquet files into DuckDB OLAP tables."
    )
    parser.add_argument(
        "--raw-dir",
        type=Path,
        default=Path("data/raw"),
        help="Directory containing aws_cur.parquet and azure_billing.parquet.",
    )
    parser.add_argument(
        "--db-path",
        type=Path,
        default=DEFAULT_DB_PATH,
        help="Path to the DuckDB database file (default: data/finops.duckdb).",
    )
    args = parser.parse_args()

    stats = ingest_raw_billing(raw_dir=args.raw_dir, db_path=args.db_path)
    print("\nOLAP Ingestion Summary:")
    for item in stats:
        print(
            f"  {item.table_name:<20} | rows: {item.row_count:>8,} | "
            f"total_cost: ${item.total_cost:>14,.2f} | time: {item.elapsed_ms:.1f} ms"
        )


if __name__ == "__main__":
    main()
