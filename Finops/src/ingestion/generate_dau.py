"""Generate mock Daily Active Users (DAU) & API telemetry and load into DuckDB.

Spans the exact billing date window so dbt unit-economics marts can
allocate shared Compute and Database cloud spend across active and
premium users.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from src.olap.db_setup import DEFAULT_DB_PATH, get_connection, initialize_schemas


def generate_dau_telemetry(
    start_date: str = "2026-11-15",
    days: int = 30,
    seed: int = 42,
) -> pd.DataFrame:
    """Create a synthetic daily application telemetry DataFrame."""
    rng = np.random.default_rng(seed)
    dates = pd.date_range(start=start_date, periods=days, freq="D")

    free_users = rng.integers(18_000, 26_000, size=days)
    premium_users = rng.integers(4_500, 7_200, size=days)

    # Weekend dip simulation for realistic SaaS traffic patterns
    is_weekend = dates.day_of_week >= 5
    free_users = np.where(is_weekend, (free_users * 0.85).astype(int), free_users)
    premium_users = np.where(is_weekend, (premium_users * 0.92).astype(int), premium_users)

    total_active_users = free_users + premium_users
    free_api_calls = free_users * rng.integers(12, 22, size=days)
    premium_api_calls = premium_users * rng.integers(45, 75, size=days)
    total_api_calls = free_api_calls + premium_api_calls

    return pd.DataFrame({
        "activity_date": dates.strftime("%Y-%m-%d"),
        "free_users": free_users.astype("int64"),
        "premium_users": premium_users.astype("int64"),
        "total_active_users": total_active_users.astype("int64"),
        "free_api_calls": free_api_calls.astype("int64"),
        "premium_api_calls": premium_api_calls.astype("int64"),
        "total_api_calls": total_api_calls.astype("int64"),
    })


def run_dau_ingestion(
    start_date: str = "2026-11-15",
    days: int = 30,
    output_path: Path = Path("data/raw/daily_active_users.parquet"),
    db_path: Path = DEFAULT_DB_PATH,
    seed: int = 42,
) -> pd.DataFrame:
    """Generate DAU Parquet file and load `raw.daily_active_users` into DuckDB."""
    dau_df = generate_dau_telemetry(start_date=start_date, days=days, seed=seed)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    dau_df.to_parquet(output_path, index=False, compression="snappy")

    conn = get_connection(db_path=db_path)
    try:
        initialize_schemas(conn)
        escaped_path = output_path.resolve().as_posix().replace("'", "''")
        conn.execute(
            f"CREATE OR REPLACE TABLE raw.daily_active_users AS SELECT * FROM read_parquet('{escaped_path}')"
        )
    finally:
        conn.close()

    return dau_df


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate Daily Active Users telemetry Parquet and load into DuckDB."
    )
    parser.add_argument("--start-date", type=str, default="2026-11-15")
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--output", type=Path, default=Path("data/raw/daily_active_users.parquet"))
    parser.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    df = run_dau_ingestion(
        start_date=args.start_date,
        days=args.days,
        output_path=args.output,
        db_path=args.db_path,
        seed=args.seed,
    )
    print(f"Generated DAU telemetry: {len(df):,} days -> {args.output}")
    print(f"Loaded table: raw.daily_active_users in {args.db_path}")
    print(f"  Avg Total DAU:   {df['total_active_users'].mean():,.0f}")
    print(f"  Avg Premium DAU: {df['premium_users'].mean():,.0f}")
    print(f"  Avg Daily APIs:  {df['total_api_calls'].mean():,.0f}")


if __name__ == "__main__":
    main()
