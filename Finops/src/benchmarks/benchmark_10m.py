"""10-Million-Row OLAP Performance Benchmark (Mid-Review Audit #2).

Generates 10,000,000 synthetic FOCUS-aligned billing rows inside DuckDB
using vectorized `range()` generation and verifies that querying
SUM(EffectiveCost) grouped by month completes in under 1.0 second.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
import time

from src.olap.db_setup import DEFAULT_DB_PATH, get_connection, initialize_schemas


TARGET_LATENCY_MS = 1000.0


@dataclass(frozen=True)
class BenchmarkResult:
    """Measured timings and monthly aggregates from the 10M-row benchmark."""

    row_count: int
    generation_ms: float
    query_cold_ms: float
    query_warm_ms: float
    passed_under_1s: bool
    monthly_totals: list[tuple[str, float, int]]


def generate_focus_benchmark_table(
    conn,
    num_rows: int = 10_000_000,
    table_name: str = "focus.billing_10m",
) -> float:
    """Populate a high-volume FOCUS benchmark table in DuckDB and return build time in ms."""
    start = time.perf_counter()
    conn.execute(
        f"""
        CREATE OR REPLACE TABLE {table_name} AS
        SELECT
            TIMESTAMP '2026-10-01 00:00:00' + ((i % 90) * INTERVAL '1 day') AS ChargePeriodStart,
            CASE WHEN i % 2 = 0 THEN 'AWS' ELSE 'Azure' END AS ProviderName,
            CASE (i % 3)
                WHEN 0 THEN 'Compute'
                WHEN 1 THEN 'Databases'
                ELSE 'Storage'
            END AS ServiceCategory,
            CAST(1.25 + (i % 100) * 0.15 AS DOUBLE) AS EffectiveCost
        FROM range({int(num_rows)}) AS t(i)
        """
    )
    return (time.perf_counter() - start) * 1000.0


def run_monthly_effective_cost_query(conn, table_name: str = "focus.billing_10m") -> tuple[float, list[tuple[str, float, int]]]:
    """Execute SUM(EffectiveCost) grouped by month and return (elapsed_ms, rows)."""
    sql = f"""
        SELECT
            strftime(date_trunc('month', ChargePeriodStart), '%Y-%m') AS billing_month,
            ROUND(SUM(EffectiveCost), 2) AS total_effective_cost,
            COUNT(*) AS row_count
        FROM {table_name}
        GROUP BY 1
        ORDER BY 1
    """
    start = time.perf_counter()
    rows = conn.execute(sql).fetchall()
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    formatted = [(str(month), float(cost), int(cnt)) for month, cost, cnt in rows]
    return elapsed_ms, formatted


def run_benchmark(
    num_rows: int = 10_000_000,
    db_path: Path = DEFAULT_DB_PATH,
    cleanup: bool = False,
) -> BenchmarkResult:
    """Run full 10M-row generation and sub-second monthly aggregation benchmark."""
    conn = get_connection(db_path=db_path, threads=4)
    try:
        initialize_schemas(conn)
        generation_ms = generate_focus_benchmark_table(conn, num_rows=num_rows)
        query_cold_ms, monthly_totals = run_monthly_effective_cost_query(conn)
        query_warm_ms, _ = run_monthly_effective_cost_query(conn)

        actual_rows = sum(item[2] for item in monthly_totals)
        passed = query_warm_ms < TARGET_LATENCY_MS

        if cleanup:
            conn.execute("DROP TABLE IF EXISTS focus.billing_10m")

        return BenchmarkResult(
            row_count=actual_rows,
            generation_ms=generation_ms,
            query_cold_ms=query_cold_ms,
            query_warm_ms=query_warm_ms,
            passed_under_1s=passed,
            monthly_totals=monthly_totals,
        )
    finally:
        conn.close()


def write_benchmark_report(result: BenchmarkResult, report_path: Path) -> None:
    """Write measured benchmark timings and monthly totals to a Markdown report."""
    report_path.parent.mkdir(parents=True, exist_ok=True)
    status = "PASSED (< 1.0s)" if result.passed_under_1s else "FAILED (>= 1.0s)"
    lines = [
        "# FinOpsFlow OLAP Performance Benchmark",
        "",
        "Mid-Review Audit #2: Query `SUM(EffectiveCost)` grouped by month over 10 million rows in under 1 second.",
        "",
        "## Benchmark Summary",
        "",
        f"- **Rows Queried:** `{result.row_count:,}`",
        f"- **Table Build Time:** `{result.generation_ms:.1f} ms`",
        f"- **Cold Query Latency:** `{result.query_cold_ms:.1f} ms`",
        f"- **Warm Query Latency:** `{result.query_warm_ms:.1f} ms`",
        f"- **Target (< 1,000 ms):** **{status}**",
        "",
        "## Monthly EffectiveCost Rollup",
        "",
        "| Billing Month | Row Count | Total EffectiveCost (USD) |",
        "| :--- | ---: | ---: |",
    ]
    for month, cost, count in result.monthly_totals:
        lines.append(f"| {month} | {count:,} | ${cost:,.2f} |")

    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the 10M-row monthly EffectiveCost OLAP benchmark."
    )
    parser.add_argument(
        "--rows",
        type=int,
        default=10_000_000,
        help="Number of synthetic FOCUS rows to benchmark (default: 10000000).",
    )
    parser.add_argument(
        "--db-path",
        type=Path,
        default=DEFAULT_DB_PATH,
        help="Path to the DuckDB OLAP database file.",
    )
    parser.add_argument(
        "--report",
        type=Path,
        default=Path("docs/benchmark_results.md"),
        help="Path to write the Markdown benchmark report.",
    )
    parser.add_argument(
        "--cleanup",
        action="store_true",
        help="Drop the temporary 10M-row table after benchmarking.",
    )
    args = parser.parse_args()

    result = run_benchmark(num_rows=args.rows, db_path=args.db_path, cleanup=args.cleanup)
    write_benchmark_report(result, args.report)

    print("=== 10M-Row OLAP Performance Benchmark ===")
    print(f"Rows Benchmarked:   {result.row_count:,}")
    print(f"Table Build Time:   {result.generation_ms:.1f} ms")
    print(f"Cold Query Latency: {result.query_cold_ms:.1f} ms")
    print(f"Warm Query Latency: {result.query_warm_ms:.1f} ms")
    print(f"Sub-1s Target Met:  {result.passed_under_1s}")
    print("\nMonthly Rollup:")
    for month, cost, count in result.monthly_totals:
        print(f"  {month} | rows: {count:>10,} | EffectiveCost: ${cost:>16,.2f}")
    print(f"\nReport saved -> {args.report}")


if __name__ == "__main__":
    main()
