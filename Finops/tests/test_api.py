"""API tests for the Day 12 FinOpsFlow FastAPI backend."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from src.analytics.anomaly_detector import run_anomaly_scan
from src.api.app import app
from src.pipeline.run_all import run_full_pipeline, temporary_env_var


def test_finopsflow_api_endpoints(tmp_path: Path) -> None:
    db_path = tmp_path / "api_test.duckdb"
    run_full_pipeline(
        rows_per_provider=200,
        days=10,
        start_date="2026-11-15",
        raw_dir=tmp_path / "raw",
        processed_dir=tmp_path / "processed",
        db_path=db_path,
        dbt_dir=Path("dbt"),
        seed=11,
    )
    run_anomaly_scan(
        db_path=db_path,
        alerts_json_path=tmp_path / "processed" / "anomaly_alerts.json",
    )

    client = TestClient(app)
    with temporary_env_var("FINOPS_DUCKDB_PATH", str(db_path)):
        health = client.get("/api/health")
        assert health.status_code == 200
        assert health.json()["database_exists"] is True

        kpis = client.get("/api/kpis")
        assert kpis.status_code == 200
        kpi_data = kpis.json()
        assert kpi_data["total_effective_cost"] > 0
        assert kpi_data["avg_cost_per_premium_user"] > 0

        daily = client.get("/api/spend/daily?provider=AWS")
        assert daily.status_code == 200
        assert all(item["provider_name"] == "AWS" for item in daily.json())

        sankey = client.get("/api/spend/sankey")
        assert sankey.status_code == 200
        sankey_data = sankey.json()
        assert len(sankey_data["nodes"]) > 0
        assert len(sankey_data["links"]) > 0

        waterfall = client.get("/api/spend/waterfall?provider=AWS")
        assert waterfall.status_code == 200
        assert waterfall.json()[-1]["kind"] == "total"

        services = client.get("/api/spend/services?provider=AWS")
        assert services.status_code == 200
        svc_rows = services.json()
        assert len(svc_rows) > 0
        assert all(item["provider_name"] == "AWS" for item in svc_rows)
        assert round(sum(item["share_pct"] for item in svc_rows), 1) == 100.0

        unit_econ = client.get("/api/unit-economics")
        assert unit_econ.status_code == 200
        assert len(unit_econ.json()) == 10

        anomalies = client.get("/api/anomalies?only_flagged=false")
        assert anomalies.status_code == 200
        assert len(anomalies.json()) > 0
