"""Tests for Day 9 Daily Active Users (DAU) telemetry ingestion."""

from __future__ import annotations

from pathlib import Path

from src.ingestion.generate_dau import generate_dau_telemetry, run_dau_ingestion
from src.olap.db_setup import get_connection


def test_generate_dau_telemetry_schema_and_totals() -> None:
    df = generate_dau_telemetry(start_date="2026-11-15", days=14, seed=10)

    assert len(df) == 14
    assert (df["free_users"] + df["premium_users"] == df["total_active_users"]).all()
    assert (df["free_api_calls"] + df["premium_api_calls"] == df["total_api_calls"]).all()
    assert (df["total_active_users"] > 0).all()


def test_run_dau_ingestion_writes_parquet_and_duckdb(tmp_path: Path) -> None:
    output_path = tmp_path / "raw" / "daily_active_users.parquet"
    db_path = tmp_path / "test_finops.duckdb"

    df = run_dau_ingestion(
        start_date="2026-11-15",
        days=10,
        output_path=output_path,
        db_path=db_path,
        seed=42,
    )

    assert output_path.exists()
    assert len(df) == 10

    conn = get_connection(db_path=db_path)
    try:
        count = conn.execute("SELECT COUNT(*) FROM raw.daily_active_users").fetchone()[0]
        assert count == 10
    finally:
        conn.close()
