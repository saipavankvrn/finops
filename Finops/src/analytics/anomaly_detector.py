"""Algorithmic cloud cost anomaly detection using Isolation Forest.

Scans daily cloud spend by provider and service category from DuckDB,
flags unexpected cost spikes relative to historical baselines, stores
results in `marts.mart_cost_anomalies`, and emits webhook alert payloads.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from src.olap.db_setup import DEFAULT_DB_PATH, get_connection, initialize_schemas


@dataclass(frozen=True)
class CostAnomalyAlert:
    """Structured cost-spike alert suitable for webhook delivery and UI display."""

    charge_date: str
    provider_name: str
    service_category: str
    observed_cost: float
    baseline_median_cost: float
    spike_pct: float
    anomaly_score: float
    severity: str


def detect_cost_anomalies(
    daily_df: pd.DataFrame,
    contamination: float = 0.08,
    min_spike_ratio: float = 1.30,
    random_state: int = 42,
) -> tuple[pd.DataFrame, list[CostAnomalyAlert]]:
    """Run Isolation Forest per (provider_name, service_category) to flag cost spikes."""
    if daily_df.empty:
        return pd.DataFrame(), []

    df = daily_df.copy()
    df["charge_date"] = pd.to_datetime(df["charge_date"]).dt.strftime("%Y-%m-%d")
    df["daily_effective_cost"] = df["daily_effective_cost"].astype("float64")

    scored_frames: list[pd.DataFrame] = []
    alerts: list[CostAnomalyAlert] = []

    for (provider, service_cat), group in df.groupby(["provider_name", "service_category"]):
        grp = group.sort_values("charge_date").copy()
        median_cost = float(grp["daily_effective_cost"].median())
        grp["baseline_median_cost"] = round(median_cost, 2)
        grp["spike_pct"] = np.where(
            median_cost > 0,
            np.round(((grp["daily_effective_cost"] - median_cost) / median_cost) * 100.0, 2),
            0.0,
        )

        if len(grp) >= 5 and median_cost > 0:
            values = grp[["daily_effective_cost"]].to_numpy()
            model = IsolationForest(contamination=contamination, random_state=random_state)
            preds = model.fit_predict(values)
            scores = model.decision_function(values)
            is_spike = (preds == -1) & (grp["daily_effective_cost"] >= median_cost * min_spike_ratio)
        else:
            scores = np.zeros(len(grp), dtype="float64")
            is_spike = grp["daily_effective_cost"] >= median_cost * min_spike_ratio

        grp["anomaly_score"] = np.round(scores, 4)
        grp["is_anomaly"] = is_spike.astype(bool)
        grp["severity"] = np.where(
            ~grp["is_anomaly"],
            "NORMAL",
            np.where(grp["spike_pct"] >= 75.0, "CRITICAL", "WARNING"),
        )
        scored_frames.append(grp)

        for _, row in grp[grp["is_anomaly"]].iterrows():
            alerts.append(
                CostAnomalyAlert(
                    charge_date=str(row["charge_date"]),
                    provider_name=str(provider),
                    service_category=str(service_cat),
                    observed_cost=round(float(row["daily_effective_cost"]), 2),
                    baseline_median_cost=round(median_cost, 2),
                    spike_pct=float(row["spike_pct"]),
                    anomaly_score=float(row["anomaly_score"]),
                    severity=str(row["severity"]),
                )
            )

    scored_df = pd.concat(scored_frames, ignore_index=True).sort_values(
        ["is_anomaly", "spike_pct"], ascending=[False, False]
    )
    alerts.sort(key=lambda a: a.spike_pct, reverse=True)
    return scored_df, alerts


def send_webhook_alert(webhook_url: str, alerts: list[CostAnomalyAlert], timeout: int = 5) -> bool:
    """POST detected cost anomaly alerts to a configured webhook endpoint."""
    payload = json.dumps({
        "service": "FinOpsFlow",
        "alert_count": len(alerts),
        "alerts": [asdict(a) for a in alerts],
    }).encode("utf-8")

    req = Request(
        webhook_url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(req, timeout=timeout) as resp:
            return 200 <= resp.status < 300
    except URLError:
        return False


def run_anomaly_scan(
    db_path: Path = DEFAULT_DB_PATH,
    alerts_json_path: Path = Path("data/processed/anomaly_alerts.json"),
    webhook_url: str | None = None,
) -> tuple[pd.DataFrame, list[CostAnomalyAlert]]:
    """Load daily spend from DuckDB, detect spikes, persist results, and emit alerts."""
    conn = get_connection(db_path=db_path)
    try:
        initialize_schemas(conn)
        daily_df = conn.execute(
            """
            SELECT
                charge_date,
                provider_name,
                service_category,
                ROUND(SUM(total_effective_cost), 2) AS daily_effective_cost
            FROM marts.mart_daily_cloud_spend
            GROUP BY 1, 2, 3
            ORDER BY 1, 2, 3
            """
        ).df()

        scored_df, alerts = detect_cost_anomalies(daily_df)
        if not scored_df.empty:
            conn.register("scored_anomalies_df", scored_df)
            conn.execute(
                "CREATE OR REPLACE TABLE marts.mart_cost_anomalies AS SELECT * FROM scored_anomalies_df"
            )
            conn.unregister("scored_anomalies_df")
    finally:
        conn.close()

    alerts_json_path.parent.mkdir(parents=True, exist_ok=True)
    alerts_json_path.write_text(
        json.dumps([asdict(a) for a in alerts], indent=2),
        encoding="utf-8",
    )

    if webhook_url and alerts:
        delivered = send_webhook_alert(webhook_url, alerts)
        print(f"Webhook delivery ({webhook_url}): {'SUCCESS' if delivered else 'FAILED (offline/unreachable)'}")

    return scored_df, alerts


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Detect daily cloud cost anomalies using Isolation Forest."
    )
    parser.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    parser.add_argument(
        "--alerts-json",
        type=Path,
        default=Path("data/processed/anomaly_alerts.json"),
    )
    parser.add_argument(
        "--webhook-url",
        type=str,
        default=None,
        help="Optional HTTP webhook URL to notify when cost spikes are detected.",
    )
    args = parser.parse_args()

    scored_df, alerts = run_anomaly_scan(
        db_path=args.db_path,
        alerts_json_path=args.alerts_json,
        webhook_url=args.webhook_url,
    )
    print(f"Scanned {len(scored_df):,} daily service cost records.")
    print(f"Detected {len(alerts)} cost anomaly alert(s) -> {args.alerts_json}")
    for alert in alerts:
        print(
            f"  [{alert.severity}] {alert.charge_date} | {alert.provider_name} "
            f"{alert.service_category}: ${alert.observed_cost:,.2f} "
            f"(baseline ${alert.baseline_median_cost:,.2f}, +{alert.spike_pct:.1f}%)"
        )


if __name__ == "__main__":
    main()
