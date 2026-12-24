"""Unit tests for the Day 11 Isolation Forest cloud cost anomaly detector."""

from __future__ import annotations

import pandas as pd

from src.analytics.anomaly_detector import detect_cost_anomalies


def test_detect_cost_anomalies_flags_injected_spike() -> None:
    dates = pd.date_range("2026-11-15", periods=15, freq="D").strftime("%Y-%m-%d")
    costs = [1000.0] * 15
    costs[10] = 2850.0  # Clear spike on 2026-11-25

    df = pd.DataFrame({
        "charge_date": dates,
        "provider_name": "AWS",
        "service_category": "Compute",
        "daily_effective_cost": costs,
    })

    scored_df, alerts = detect_cost_anomalies(df, contamination=0.1, min_spike_ratio=1.30)

    assert len(scored_df) == 15
    assert len(alerts) == 1
    assert alerts[0].charge_date == "2026-11-25"
    assert alerts[0].observed_cost == 2850.0
    assert alerts[0].severity == "CRITICAL"
