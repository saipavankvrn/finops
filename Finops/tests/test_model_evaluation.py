"""Tests for Isolation Forest model evaluation metrics and report generation."""

from __future__ import annotations

from pathlib import Path

from src.analytics.evaluate_model import (
    build_labeled_spend_dataset,
    evaluate_detector,
    write_evaluation_report,
)


def test_isolation_forest_evaluation_achieves_high_f1(tmp_path: Path) -> None:
    labeled_df = build_labeled_spend_dataset(days=60, seed=42)
    metrics = evaluate_detector(labeled_df, contamination=0.08, min_spike_ratio=1.30)

    assert metrics.precision >= 0.80
    assert metrics.recall >= 0.80
    assert metrics.f1_score >= 0.80

    report_path = tmp_path / "model_evaluation.md"
    write_evaluation_report([metrics], report_path)
    assert report_path.exists()
    assert "F1-Score" in report_path.read_text(encoding="utf-8")
