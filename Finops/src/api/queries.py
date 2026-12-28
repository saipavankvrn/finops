"""Read-only DuckDB analytical queries powering the FinOpsFlow REST API."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import duckdb

from src.olap.db_setup import DEFAULT_DB_PATH


def get_db_path() -> Path:
    """Resolve the active DuckDB path from env var or default location."""
    return Path(os.environ.get("FINOPS_DUCKDB_PATH", str(DEFAULT_DB_PATH)))


def _connect_readonly(db_path: Path) -> duckdb.DuckDBPyConnection:
    if not db_path.exists():
        raise FileNotFoundError(
            f"DuckDB database not found at {db_path}. "
            "Run `python -m src.pipeline.run_all` first."
        )
    try:
        return duckdb.connect(str(db_path), read_only=True)
    except duckdb.ConnectionException:
        # Fallback when an active writer connection exists in the same process (e.g., pytest after dbtRunner)
        return duckdb.connect(str(db_path))


def _table_exists(conn: duckdb.DuckDBPyConnection, schema: str, table: str) -> bool:
    row = conn.execute(
        """
        SELECT COUNT(*)
        FROM information_schema.tables
        WHERE table_schema = ? AND table_name = ?
        """,
        [schema, table],
    ).fetchone()
    return bool(row and row[0] > 0)


def _build_spend_filters(
    provider: str | None,
    business_unit: str | None,
) -> tuple[str, list[Any]]:
    clauses: list[str] = []
    params: list[Any] = []
    if provider and provider != "ALL":
        clauses.append("provider_name = ?")
        params.append(provider)
    if business_unit and business_unit != "ALL":
        clauses.append("business_unit = ?")
        params.append(business_unit)
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    return where_sql, params


def fetch_kpis(
    db_path: Path | None = None,
    provider: str | None = None,
    business_unit: str | None = None,
) -> dict[str, Any]:
    """Return executive summary KPIs across cloud spend, savings, unit economics, and anomalies."""
    target_db = db_path or get_db_path()
    where_sql, params = _build_spend_filters(provider, business_unit)

    conn = _connect_readonly(target_db)
    try:
        billed, effective, savings, days_count = conn.execute(
            f"""
            SELECT
                COALESCE(ROUND(SUM(total_billed_cost), 2), 0.0),
                COALESCE(ROUND(SUM(total_effective_cost), 2), 0.0),
                COALESCE(ROUND(SUM(total_discount_savings), 2), 0.0),
                COUNT(DISTINCT charge_date)
            FROM marts.mart_daily_cloud_spend
            {where_sql}
            """,
            params,
        ).fetchone()

        avg_active, avg_premium, avg_1k_api = conn.execute(
            """
            SELECT
                COALESCE(ROUND(AVG(cost_per_active_user), 4), 0.0),
                COALESCE(ROUND(AVG(cost_per_premium_user), 4), 0.0),
                COALESCE(ROUND(AVG(cost_per_1k_api_calls), 4), 0.0)
            FROM marts.mart_unit_economics
            """
        ).fetchone()

        anomaly_count = 0
        if _table_exists(conn, "marts", "mart_cost_anomalies"):
            anomaly_count = int(
                conn.execute(
                    "SELECT COUNT(*) FROM marts.mart_cost_anomalies WHERE is_anomaly = TRUE"
                ).fetchone()[0]
            )

        providers = [
            row[0]
            for row in conn.execute(
                "SELECT DISTINCT provider_name FROM marts.mart_daily_cloud_spend ORDER BY 1"
            ).fetchall()
        ]
        business_units = [
            row[0]
            for row in conn.execute(
                "SELECT DISTINCT business_unit FROM marts.mart_daily_cloud_spend ORDER BY 1"
            ).fetchall()
        ]

        return {
            "total_billed_cost": float(billed),
            "total_effective_cost": float(effective),
            "total_discount_savings": float(savings),
            "billing_days": int(days_count),
            "avg_cost_per_active_user": float(avg_active),
            "avg_cost_per_premium_user": float(avg_premium),
            "avg_cost_per_1k_api_calls": float(avg_1k_api),
            "anomaly_count": anomaly_count,
            "filters": {
                "providers": providers,
                "business_units": business_units,
            },
        }
    finally:
        conn.close()


def fetch_daily_spend(
    db_path: Path | None = None,
    provider: str | None = None,
    business_unit: str | None = None,
) -> list[dict[str, Any]]:
    """Return daily spend grouped by date, provider, and service category."""
    target_db = db_path or get_db_path()
    where_sql, params = _build_spend_filters(provider, business_unit)

    conn = _connect_readonly(target_db)
    try:
        rows = conn.execute(
            f"""
            SELECT
                strftime(charge_date, '%Y-%m-%d') AS charge_date,
                provider_name,
                service_category,
                ROUND(SUM(total_effective_cost), 2) AS effective_cost,
                ROUND(SUM(total_billed_cost), 2) AS billed_cost
            FROM marts.mart_daily_cloud_spend
            {where_sql}
            GROUP BY 1, 2, 3
            ORDER BY 1, 2, 3
            """,
            params,
        ).fetchall()
        return [
            {
                "charge_date": r[0],
                "provider_name": r[1],
                "service_category": r[2],
                "effective_cost": float(r[3]),
                "billed_cost": float(r[4]),
            }
            for r in rows
        ]
    finally:
        conn.close()


def fetch_sankey_flow(
    db_path: Path | None = None,
    provider: str | None = None,
    business_unit: str | None = None,
) -> dict[str, Any]:
    """Build Sankey nodes & links: Total Spend -> Provider -> BusinessUnit -> ServiceCategory -> Cost per Unit."""
    target_db = db_path or get_db_path()
    where_sql, params = _build_spend_filters(provider, business_unit)

    conn = _connect_readonly(target_db)
    try:
        prov_rows = conn.execute(
            f"""
            SELECT provider_name, ROUND(SUM(total_effective_cost), 2)
            FROM marts.mart_daily_cloud_spend
            {where_sql}
            GROUP BY 1
            ORDER BY 2 DESC
            """,
            params,
        ).fetchall()

        bu_rows = conn.execute(
            f"""
            SELECT provider_name, business_unit, ROUND(SUM(total_effective_cost), 2)
            FROM marts.mart_daily_cloud_spend
            {where_sql}
            GROUP BY 1, 2
            ORDER BY 3 DESC
            """,
            params,
        ).fetchall()

        svc_rows = conn.execute(
            f"""
            SELECT business_unit, service_category, ROUND(SUM(total_effective_cost), 2)
            FROM marts.mart_daily_cloud_spend
            {where_sql}
            GROUP BY 1, 2
            ORDER BY 3 DESC
            """,
            params,
        ).fetchall()

        unit_metrics = conn.execute(
            """
            SELECT
                COALESCE(ROUND(AVG(shared_infra_cost_per_user), 4), 0.0),
                COALESCE(ROUND(AVG(cost_per_active_user), 4), 0.0),
                COALESCE(ROUND(AVG(cost_per_premium_user), 4), 0.0)
            FROM marts.mart_unit_economics
            """
        ).fetchone()

        shared_per_user, active_per_user, premium_per_user = unit_metrics
        shared_label = f"Shared Infra ($ {shared_per_user:.2f}/DAU)"
        storage_label = f"Data & Storage ($ {max(active_per_user - shared_per_user, 0.0):.2f}/DAU)"
        premium_label = f"Premium Unit Pool ($ {premium_per_user:.2f}/Premium)"

        links: list[dict[str, Any]] = []
        root_label = "Total Cloud Spend"
        for prov, val in prov_rows:
            links.append({"source": root_label, "target": f"Cloud: {prov}", "value": float(val)})

        for prov, bu, val in bu_rows:
            links.append({"source": f"Cloud: {prov}", "target": f"BU: {bu}", "value": float(val)})

        cat_totals: dict[str, float] = {}
        for bu, cat, val in svc_rows:
            links.append({"source": f"BU: {bu}", "target": f"Svc: {cat}", "value": float(val)})
            cat_totals[cat] = cat_totals.get(cat, 0.0) + float(val)

        for cat, val in cat_totals.items():
            if cat in ("Compute", "Databases"):
                # Split compute/DB allocation visually into Shared DAU pool & Premium User pool
                premium_share = round(val * 0.55, 2)
                shared_share = round(val - premium_share, 2)
                links.append({"source": f"Svc: {cat}", "target": shared_label, "value": shared_share})
                links.append({"source": f"Svc: {cat}", "target": premium_label, "value": premium_share})
            else:
                links.append({"source": f"Svc: {cat}", "target": storage_label, "value": round(val, 2)})

        node_names: list[str] = []
        for link in links:
            for endpoint in (link["source"], link["target"]):
                if endpoint not in node_names:
                    node_names.append(endpoint)

        return {
            "nodes": [{"name": name} for name in node_names],
            "links": links,
        }
    finally:
        conn.close()


def fetch_waterfall_breakdown(
    db_path: Path | None = None,
    provider: str | None = None,
    business_unit: str | None = None,
) -> list[dict[str, Any]]:
    """Return Waterfall chart steps from gross BilledCost down to Net EffectiveCost."""
    target_db = db_path or get_db_path()
    where_sql, params = _build_spend_filters(provider, business_unit)
    conn = _connect_readonly(target_db)
    try:
        rows = conn.execute(
            f"""
            SELECT
                provider_name,
                ROUND(SUM(total_billed_cost), 2) AS billed,
                ROUND(SUM(total_discount_savings), 2) AS savings,
                ROUND(SUM(total_effective_cost), 2) AS effective
            FROM marts.mart_daily_cloud_spend
            {where_sql}
            GROUP BY 1
            ORDER BY 2 DESC
            """,
            params,
        ).fetchall()

        steps: list[dict[str, Any]] = []
        total_effective = 0.0
        for prov, billed, savings, effective in rows:
            steps.append({"label": f"{prov} Gross Billed", "value": float(billed), "kind": "increase"})
            if float(savings) > 0:
                steps.append({"label": f"{prov} Commitment Discounts", "value": -float(savings), "kind": "decrease"})
            total_effective += float(effective)

        steps.append({"label": "Net Effective Spend", "value": round(total_effective, 2), "kind": "total"})
        return steps
    finally:
        conn.close()


def fetch_service_breakdown(
    db_path: Path | None = None,
    provider: str | None = None,
    business_unit: str | None = None,
) -> list[dict[str, Any]]:
    """Return spend and savings breakdown grouped by Provider and ServiceCategory."""
    target_db = db_path or get_db_path()
    where_sql, params = _build_spend_filters(provider, business_unit)
    conn = _connect_readonly(target_db)
    try:
        rows = conn.execute(
            f"""
            SELECT
                provider_name,
                service_category,
                SUM(line_item_count) AS line_items,
                ROUND(SUM(total_billed_cost), 2) AS billed_cost,
                ROUND(SUM(total_effective_cost), 2) AS effective_cost,
                ROUND(SUM(total_discount_savings), 2) AS discount_savings
            FROM marts.mart_daily_cloud_spend
            {where_sql}
            GROUP BY 1, 2
            ORDER BY 5 DESC
            """,
            params,
        ).fetchall()
        grand_total = sum(float(r[4]) for r in rows) or 1.0
        return [
            {
                "provider_name": r[0],
                "service_category": r[1],
                "line_items": int(r[2]),
                "billed_cost": float(r[3]),
                "effective_cost": float(r[4]),
                "discount_savings": float(r[5]),
                "share_pct": round((float(r[4]) / grand_total) * 100.0, 2),
            }
            for r in rows
        ]
    finally:
        conn.close()


def fetch_unit_economics(db_path: Path | None = None) -> list[dict[str, Any]]:
    """Return daily unit economics metrics from `marts.mart_unit_economics`."""
    target_db = db_path or get_db_path()
    conn = _connect_readonly(target_db)
    try:
        rows = conn.execute(
            """
            SELECT
                strftime(charge_date, '%Y-%m-%d') AS charge_date,
                compute_cost,
                database_cost,
                shared_infra_cost,
                storage_and_other_cost,
                total_daily_cloud_cost,
                free_users,
                premium_users,
                total_active_users,
                total_api_calls,
                cost_per_active_user,
                shared_infra_cost_per_user,
                cost_per_premium_user,
                cost_per_1k_api_calls,
                COALESCE(dod_unit_cost_change_pct, 0.0)
            FROM marts.mart_unit_economics
            ORDER BY 1
            """
        ).fetchall()
        return [
            {
                "charge_date": r[0],
                "compute_cost": float(r[1]),
                "database_cost": float(r[2]),
                "shared_infra_cost": float(r[3]),
                "storage_and_other_cost": float(r[4]),
                "total_daily_cloud_cost": float(r[5]),
                "free_users": int(r[6]),
                "premium_users": int(r[7]),
                "total_active_users": int(r[8]),
                "total_api_calls": int(r[9]),
                "cost_per_active_user": float(r[10]),
                "shared_infra_cost_per_user": float(r[11]),
                "cost_per_premium_user": float(r[12]),
                "cost_per_1k_api_calls": float(r[13]),
                "dod_unit_cost_change_pct": float(r[14]),
            }
            for r in rows
        ]
    finally:
        conn.close()


def fetch_anomalies(
    db_path: Path | None = None,
    only_flagged: bool = True,
) -> list[dict[str, Any]]:
    """Return cost anomaly records from `marts.mart_cost_anomalies`."""
    target_db = db_path or get_db_path()
    conn = _connect_readonly(target_db)
    try:
        if not _table_exists(conn, "marts", "mart_cost_anomalies"):
            return []
        where_clause = "WHERE is_anomaly = TRUE" if only_flagged else ""
        rows = conn.execute(
            f"""
            SELECT
                charge_date,
                provider_name,
                service_category,
                daily_effective_cost,
                baseline_median_cost,
                spike_pct,
                anomaly_score,
                is_anomaly,
                severity
            FROM marts.mart_cost_anomalies
            {where_clause}
            ORDER BY is_anomaly DESC, spike_pct DESC
            """
        ).fetchall()
        return [
            {
                "charge_date": str(r[0]),
                "provider_name": r[1],
                "service_category": r[2],
                "observed_cost": float(r[3]),
                "baseline_median_cost": float(r[4]),
                "spike_pct": float(r[5]),
                "anomaly_score": float(r[6]),
                "is_anomaly": bool(r[7]),
                "severity": r[8],
            }
            for r in rows
        ]
    finally:
        conn.close()
