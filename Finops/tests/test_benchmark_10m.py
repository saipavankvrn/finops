"""Tests for the Day 8 10M-row OLAP benchmark module."""

from __future__ import annotations

from pathlib import Path

from src.benchmarks.benchmark_10m import run_benchmark, write_benchmark_report


def test_monthly_effective_cost_benchmark_runs_under_one_second(tmp_path: Path) -> None:
    db_path = tmp_path / "bench.duckdb"
    report_path = tmp_path / "benchmark_results.md"

    result = run_benchmark(num_rows=100_000, db_path=db_path, cleanup=True)
    write_benchmark_report(result, report_path)

    assert result.row_count == 100_000
    assert result.passed_under_1s is True
    assert result.query_warm_ms < 1000.0
    assert len(result.monthly_totals) == 3
    assert report_path.exists()
    assert "PASSED (< 1.0s)" in report_path.read_text(encoding="utf-8")
