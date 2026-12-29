# FinOpsFlow — Final Project Report

**Intern:** Kopparthi Sai Pavan (Employee ID: `075a31d2c82d`)
**Role:** Data Associate L1 Intern — Data Analytics
**Organization:** Infotact Solutions
**Project Title:** *"FinOpsFlow": Cloud Cost Intelligence & Unit Economics Engine*
**Project Cycle:** 05 December 2026 – 05 January 2027

---

## 1. Executive Summary

Organizations operating across AWS and Azure struggle with fragmented billing schemas and high-volume cost exports that answer *"How much did we spend on EC2?"* but fail to answer *"How much cloud infrastructure did it cost to serve one active or premium customer?"*

**FinOpsFlow** solves this by standardizing multi-cloud billing exports into the open-source **FinOps FOCUS 1.0** schema, storing data in a sub-second columnar OLAP warehouse (**DuckDB**), transforming cost and application telemetry into **Unit Economics** metrics using **dbt**, flagging unexpected cost spikes via **Isolation Forest** anomaly detection, and surfacing interactive **Sankey**, **Waterfall**, and **Unit Economics** visualizations in a **React + FastAPI** executive dashboard.

---

## 2. System Architecture & Technology Stack

- **Data Ingestion & Generation (`Python`, `NumPy`, `Pandas`, `PyArrow`):** Synthetic AWS Cost & Usage Report (CUR) and Azure Cost Management generators outputting compressed Snappy Parquet datasets alongside Daily Active Users (DAU) telemetry.
- **FOCUS 1.0 Standardization (`src/focus/`):** Enforces a strict 22-column PyArrow schema (`FOCUS_ARROW_SCHEMA`) with automated null/taxonomy validation and cross-cloud parity auditing (`AmazonEC2` and `Virtual Machines` mapped identically to `ServiceCategory = Compute`).
- **Columnar OLAP Engine (`DuckDB` + optional `ClickHouse`):** Multi-threaded analytical storage (`raw`, `focus`, `marts` schemas) delivering sub-second aggregations across millions of rows.
- **Transformation & Testing (`dbt-duckdb`):** Builds UTC-normalized staging views (`stg_focus_billing`, `stg_daily_active_users`) and analytical marts (`mart_daily_cloud_spend`, `mart_monthly_cloud_spend`, `mart_unit_economics`) verified by 33 automated `dbt` data tests.
- **ML Anomaly Detection (`scikit-learn IsolationForest`):** Scans daily service spend against historical baselines, writes flagged spikes to `marts.mart_cost_anomalies` and JSON, and supports HTTP webhook alerting.
- **Executive Web Application (`FastAPI` + `React` + `Vite` + `Plotly`):** REST API with interactive Cloud Provider and Business Unit filters, KPI cards, 5-level Sankey allocation diagram, Spend Waterfall bridge, Unit Economics trend chart, Anomaly Alerts ledger, and CSV export.

---

## 3. Key Results & Benchmarks

1. **Cross-Cloud FOCUS 1.0 Parity:** Verified `100,000` unified billing records (`50,000` AWS + `50,000` Azure) conforming identically to the 22-column FOCUS 1.0 schema.
2. **10M-Row Sub-Second OLAP Query:** Benchmarked `SUM(EffectiveCost)` grouped by month over `10,000,000` rows in **375.4 ms cold** and **327.3 ms warm** latency (exceeding the `< 1,000 ms` target by 3x).
3. **Unit Economics Attribution:** Joined cloud billing with 30 days of DAU and API telemetry to compute daily `cost_per_active_user`, `shared_infra_cost_per_user`, `cost_per_premium_user`, `cost_per_1k_api_calls`, and day-over-day % shifts.
4. **Automated Verification:** Backed by **33 passing `dbt` data/reconciliation tests** and **12 passing `pytest` unit, integration, benchmark, and FastAPI endpoint tests**.

---

## 4. Conclusion & Future Enhancements

FinOpsFlow transitions cloud cost reporting from fragmented spreadsheets to a unified, unit-economics-driven FinOps platform. Future extensions include live AWS S3 CUR / Azure Storage Blob connectors, automated Slack/Teams webhook alert routing, and ClickHouse horizontal cluster deployment via the included `docker-compose.yml`.
