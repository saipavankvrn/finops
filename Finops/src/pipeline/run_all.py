"""End-to-end FinOpsFlow pipeline runner.

Executes all stages sequentially in a single command:
1. Generate mock AWS CUR & Azure billing Parquet datasets
2. Load raw Parquet tables into DuckDB OLAP (`raw` schema)
3. Normalize & audit cross-cloud FOCUS 1.0 records into `focus.billing`
4. Generate Daily Active Users (DAU) telemetry into `raw.daily_active_users`
5. Run `dbt` transformations (`focus` staging views & `marts` tables)
6. Run `dbt` data-quality & financial reconciliation tests
"""

from __future__ import annotations

import argparse
from contextlib import contextmanager
from dataclasses import dataclass
import os
from pathlib import Path
import time
from typing import Iterator

from dbt.cli.main import dbtRunner

from src.analytics.anomaly_detector import run_anomaly_scan
from src.focus.run_focus_pipeline import run_unified_focus_pipeline
from src.ingestion.generate_dau import run_dau_ingestion
from src.ingestion.generate_mock_billing import generate_aws_cur, generate_azure_billing
from src.ingestion.load_raw_olap import ingest_raw_billing
from src.olap.db_setup import DEFAULT_DB_PATH, get_connection
import numpy as np


@dataclass(frozen=True)
class PipelineSummary:
    """High-level execution metrics from an end-to-end FinOpsFlow run."""

    focus_rows: int
    dau_days: int
    total_effective_cost: float
    avg_cost_per_active_user: float
    avg_cost_per_premium_user: float
    anomaly_count: int
    elapsed_seconds: float


@contextmanager
def temporary_env_var(key: str, value: str) -> Iterator[None]:
    """Temporarily set an environment variable and restore its previous value."""
    previous = os.environ.get(key)
    os.environ[key] = value
    try:
        yield
    finally:
        if previous is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = previous


def _run_dbt_command(args: list[str]) -> None:
    """Invoke dbt CLI programmatically and raise on failure."""
    runner = dbtRunner()
    result = runner.invoke(args)
    if not result.success:
        raise RuntimeError(f"dbt command failed ({' '.join(args)}): {result.exception}")


def run_full_pipeline(
    rows_per_provider: int = 50_000,
    days: int = 30,
    start_date: str = "2026-11-15",
    raw_dir: Path = Path("data/raw"),
    processed_dir: Path = Path("data/processed"),
    db_path: Path = DEFAULT_DB_PATH,
    dbt_dir: Path = Path("dbt"),
    seed: int = 42,
) -> PipelineSummary:
    """Run the complete FinOpsFlow ingestion, FOCUS 1.0, OLAP, and dbt pipeline."""
    start = time.perf_counter()

    # Step 1: Generate mock multi-cloud billing Parquet datasets
    rng = np.random.default_rng(seed)
    raw_dir.mkdir(parents=True, exist_ok=True)
    aws_df = generate_aws_cur(rows_per_provider, start_date, days, rng)
    azure_df = generate_azure_billing(rows_per_provider, start_date, days, rng)
    aws_df.to_parquet(raw_dir / "aws_cur.parquet", index=False, compression="snappy")
    azure_df.to_parquet(raw_dir / "azure_billing.parquet", index=False, compression="snappy")

    # Step 2: Load raw Parquet tables into DuckDB
    ingest_raw_billing(raw_dir=raw_dir, db_path=db_path)

    # Step 3: Normalize AWS + Azure into FOCUS 1.0, audit parity, and load focus.billing
    focus_result = run_unified_focus_pipeline(
        raw_dir=raw_dir,
        processed_dir=processed_dir,
        db_path=db_path,
    )

    # Step 4: Generate & ingest Daily Active Users (DAU) telemetry
    dau_df = run_dau_ingestion(
        start_date=start_date,
        days=days,
        output_path=raw_dir / "daily_active_users.parquet",
        db_path=db_path,
        seed=seed,
    )

    # Step 5 & 6: Build and test dbt models against the target DuckDB file
    resolved_dbt = str(dbt_dir.resolve())
    with temporary_env_var("FINOPS_DUCKDB_PATH", str(db_path.resolve())):
        _run_dbt_command(["run", "--project-dir", resolved_dbt, "--profiles-dir", resolved_dbt])
        _run_dbt_command(["test", "--project-dir", resolved_dbt, "--profiles-dir", resolved_dbt])

    # Step 7: Run Isolation Forest anomaly detection
    _, alerts = run_anomaly_scan(
        db_path=db_path,
        alerts_json_path=processed_dir / "anomaly_alerts.json",
    )

    conn = get_connection(db_path=db_path)
    try:
        avg_active, avg_premium = conn.execute(
            """
            SELECT
                ROUND(AVG(cost_per_active_user), 4),
                ROUND(AVG(cost_per_premium_user), 4)
            FROM marts.mart_unit_economics
            """
        ).fetchone()
    finally:
        conn.close()

    elapsed_seconds = time.perf_counter() - start
    return PipelineSummary(
        focus_rows=focus_result.total_rows,
        dau_days=len(dau_df),
        total_effective_cost=focus_result.total_effective_cost,
        avg_cost_per_active_user=float(avg_active),
        avg_cost_per_premium_user=float(avg_premium),
        anomaly_count=len(alerts),
        elapsed_seconds=elapsed_seconds,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Run full end-to-end FinOpsFlow pipeline.")
    parser.add_argument("--rows", type=int, default=50_000, help="Billing rows per provider.")
    parser.add_argument("--days", type=int, default=30, help="Billing & telemetry day window.")
    parser.add_argument("--start-date", type=str, default="2026-11-15", help="Start date (YYYY-MM-DD).")
    parser.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH, help="DuckDB database path.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed.")
    args = parser.parse_args()

    summary = run_full_pipeline(
        rows_per_provider=args.rows,
        days=args.days,
        start_date=args.start_date,
        db_path=args.db_path,
        seed=args.seed,
    )

    print("\n=== FinOpsFlow End-to-End Pipeline Summary ===")
    print(f"Unified FOCUS Rows:        {summary.focus_rows:,}")
    print(f"Telemetry Days Joined:     {summary.dau_days}")
    print(f"Total EffectiveCost:       ${summary.total_effective_cost:,.2f}")
    print(f"Avg Cost / Active User:    ${summary.avg_cost_per_active_user:,.4f}")
    print(f"Avg Cost / Premium User:   ${summary.avg_cost_per_premium_user:,.4f}")
    print(f"Cost Spike Alerts Found:   {summary.anomaly_count}")
    print(f"Total Pipeline Duration:   {summary.elapsed_seconds:.2f} s")


if __name__ == "__main__":
    main()
