"""Run the unified multi-cloud FOCUS 1.0 pipeline and load `focus.billing` into DuckDB."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
import time

import pyarrow as pa
import pyarrow.parquet as pq

from src.focus.audit_focus import audit_cross_cloud_tables
from src.focus.aws_mapper import run_aws_normalization
from src.focus.azure_mapper import run_azure_normalization
from src.focus.schema import validate_focus_table
from src.olap.db_setup import DEFAULT_DB_PATH, get_connection, initialize_schemas


@dataclass(frozen=True)
class UnifiedPipelineResult:
    """Summary metrics for the unified multi-cloud FOCUS 1.0 load."""

    unified_parquet_path: Path
    db_path: Path
    total_rows: int
    total_billed_cost: float
    total_effective_cost: float
    elapsed_ms: float


def run_unified_focus_pipeline(
    raw_dir: Path = Path("data/raw"),
    processed_dir: Path = Path("data/processed"),
    db_path: Path = DEFAULT_DB_PATH,
) -> UnifiedPipelineResult:
    """Normalize AWS + Azure billing, combine into FOCUS 1.0, and load DuckDB `focus.billing`."""
    start = time.perf_counter()

    aws_focus_path = processed_dir / "aws_focus.parquet"
    azure_focus_path = processed_dir / "azure_focus.parquet"
    unified_path = processed_dir / "focus_unified.parquet"

    aws_table = run_aws_normalization(
        input_path=raw_dir / "aws_cur.parquet",
        output_path=aws_focus_path,
    )
    azure_table = run_azure_normalization(
        input_path=raw_dir / "azure_billing.parquet",
        output_path=azure_focus_path,
    )

    audit_cross_cloud_tables(aws_table, azure_table)

    unified_table = pa.concat_tables([aws_table, azure_table])
    validate_focus_table(unified_table)

    processed_dir.mkdir(parents=True, exist_ok=True)
    pq.write_table(unified_table, unified_path, compression="snappy")

    conn = get_connection(db_path=db_path)
    try:
        initialize_schemas(conn)
        escaped_path = unified_path.resolve().as_posix().replace("'", "''")
        conn.execute(
            f"CREATE OR REPLACE TABLE focus.billing AS SELECT * FROM read_parquet('{escaped_path}')"
        )
        total_rows, total_billed, total_effective = conn.execute(
            """
            SELECT
                COUNT(*),
                COALESCE(SUM(BilledCost), 0.0),
                COALESCE(SUM(EffectiveCost), 0.0)
            FROM focus.billing
            """
        ).fetchone()
    finally:
        conn.close()

    elapsed_ms = (time.perf_counter() - start) * 1000.0
    return UnifiedPipelineResult(
        unified_parquet_path=unified_path,
        db_path=db_path,
        total_rows=int(total_rows),
        total_billed_cost=float(total_billed),
        total_effective_cost=float(total_effective),
        elapsed_ms=elapsed_ms,
    )


def print_sql_verification(db_path: Path = DEFAULT_DB_PATH) -> None:
    """Query `focus.billing` in DuckDB to print provider and category spend breakdowns."""
    conn = get_connection(db_path=db_path)
    try:
        print("\nProvider Breakdown (focus.billing):")
        for provider, rows, billed, effective in conn.execute(
            """
            SELECT
                ProviderName,
                COUNT(*) AS row_count,
                ROUND(SUM(BilledCost), 2) AS total_billed,
                ROUND(SUM(EffectiveCost), 2) AS total_effective
            FROM focus.billing
            GROUP BY 1
            ORDER BY 4 DESC
            """
        ).fetchall():
            print(
                f"  {provider:<8} | rows: {rows:>8,} | "
                f"Billed: ${billed:>14,.2f} | Effective: ${effective:>14,.2f}"
            )

        print("\nUnified Spend by ServiceCategory (AWS + Azure Combined):")
        for category, rows, effective in conn.execute(
            """
            SELECT
                ServiceCategory,
                COUNT(*) AS row_count,
                ROUND(SUM(EffectiveCost), 2) AS total_effective
            FROM focus.billing
            GROUP BY 1
            ORDER BY 3 DESC
            """
        ).fetchall():
            print(f"  {category:<22} | rows: {rows:>8,} | EffectiveCost: ${effective:>14,.2f}")
    finally:
        conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run unified AWS + Azure FOCUS 1.0 pipeline and load DuckDB."
    )
    parser.add_argument(
        "--raw-dir",
        type=Path,
        default=Path("data/raw"),
        help="Directory containing raw AWS and Azure Parquet files.",
    )
    parser.add_argument(
        "--processed-dir",
        type=Path,
        default=Path("data/processed"),
        help="Directory for normalized FOCUS Parquet outputs.",
    )
    parser.add_argument(
        "--db-path",
        type=Path,
        default=DEFAULT_DB_PATH,
        help="Path to the DuckDB OLAP database file.",
    )
    args = parser.parse_args()

    result = run_unified_focus_pipeline(
        raw_dir=args.raw_dir,
        processed_dir=args.processed_dir,
        db_path=args.db_path,
    )
    print(f"Unified FOCUS 1.0 Pipeline Complete -> {result.unified_parquet_path}")
    print(f"Loaded table: focus.billing in {result.db_path}")
    print(
        f"  Total rows: {result.total_rows:,} | "
        f"BilledCost: ${result.total_billed_cost:,.2f} | "
        f"EffectiveCost: ${result.total_effective_cost:,.2f} | "
        f"Elapsed: {result.elapsed_ms:.1f} ms"
    )
    print_sql_verification(db_path=args.db_path)


if __name__ == "__main__":
    main()
