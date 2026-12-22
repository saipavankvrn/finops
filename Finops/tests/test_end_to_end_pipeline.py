"""Integration test for the Day 10 end-to-end FinOpsFlow pipeline runner."""

from __future__ import annotations

from pathlib import Path

from src.pipeline.run_all import run_full_pipeline


def test_run_full_pipeline_executes_all_stages_cleanly(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    processed_dir = tmp_path / "processed"
    db_path = tmp_path / "e2e_finops.duckdb"
    dbt_dir = Path("dbt")

    summary = run_full_pipeline(
        rows_per_provider=150,
        days=7,
        start_date="2026-11-15",
        raw_dir=raw_dir,
        processed_dir=processed_dir,
        db_path=db_path,
        dbt_dir=dbt_dir,
        seed=99,
    )

    assert summary.focus_rows == 300
    assert summary.dau_days == 7
    assert summary.total_effective_cost > 0
    assert summary.avg_cost_per_active_user > 0
    assert summary.avg_cost_per_premium_user > 0
    assert db_path.exists()
