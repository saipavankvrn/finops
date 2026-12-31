# FinOpsFlow — Final Presentation Deck (10 Slides)

> Use each `## Slide X` section directly when building your PowerPoint / Google Slides / Canva presentation.

---

## Slide 1: Title Slide
- **Title:** FinOpsFlow: Cloud Cost Intelligence & Unit Economics Engine
- **Subtitle:** Multi-Cloud FOCUS 1.0 Normalization, Sub-Second OLAP, dbt Unit Economics & ML Anomaly Detection
- **Presenter:** Kopparthi Sai Pavan (Data Associate L1 Intern — Data Analytics)
- **Organization:** Infotact Solutions | Employee ID: `075a31d2c82d`

---

## Slide 2: Problem Statement
- Enterprises spend heavily across **AWS** and **Azure**, generating millions of billing rows in incompatible vendor schemas (`lineItem/UnblendedCost` vs. `CostInBillingCurrency`).
- Legacy dashboards only report aggregate spend (*"Total EC2 Cost"*), failing to answer executive unit-economic questions:
  - **"How much cloud infrastructure did it cost to support one Active User or one Premium User today?"**
- Cost spikes from bad deployments often go unnoticed until end-of-month invoicing.

---

## Slide 3: Solution Overview — FinOpsFlow
- **Standardize:** Normalize raw AWS CUR and Azure Billing into the open-source **FinOps FOCUS 1.0** schema.
- **Accelerate:** Query millions of columnar rows in **sub-second** latency using **DuckDB** (plus optional ClickHouse).
- **Attribute:** Join cloud spend with Daily Active Users (DAU) & API telemetry in **dbt** to compute unit economics.
- **Detect & Visualize:** Catch spend spikes with **Isolation Forest** ML and surface **Sankey**, **Waterfall**, and **Unit Cost** insights in a **React + FastAPI** dashboard.

---

## Slide 4: System Architecture
- **Layer 1 — Ingestion (`Python` / `PyArrow`):** Synthetic AWS CUR (50k), Azure Billing (50k), and 30-day DAU telemetry stored in Snappy Parquet.
- **Layer 2 — FOCUS 1.0 Engine (`src/focus/`):** Enforces a strict 22-column PyArrow schema & cross-cloud parity (`AWS EC2` & `Azure VM` → `ServiceCategory = Compute`).
- **Layer 3 — Warehouse & Transformation (`DuckDB` + `dbt`):** `raw` → `focus` → `marts` (`mart_daily_cloud_spend`, `mart_monthly_cloud_spend`, `mart_unit_economics`).
- **Layer 4 — ML & Web App (`IsolationForest` + `FastAPI` + `React/Plotly`):** Automated anomaly detection, REST API, and interactive executive UI.

---

## Slide 5: FOCUS 1.0 Cross-Cloud Standardization
- Maps **AWS** (`lineItem/UnblendedCost`, `lineItem/BlendedCost`, `product/servicecode`) and **Azure** (`CostInBillingCurrency`, `MeterCategory`, JSON `Tags`) into one identical schema.
- Automated `audit_focus.py` proves 22/22 column & type parity across `100,000` unified records (`$5,076,541` net effective spend, `$153,319` commitment savings).

---

## Slide 6: High-Speed OLAP Performance Benchmark
- **Requirement:** Query `SUM(EffectiveCost)` grouped by month over **10 million rows** in **< 1 second**.
- **Benchmark Results (`DuckDB`):**
  - Rows Benchmarked: **10,000,000**
  - Table Build Time: **6,222.6 ms**
  - Cold Query Latency: **375.4 ms**
  - Warm Query Latency: **327.3 ms** (**3x faster than the 1,000 ms target**)

---

## Slide 7: Unit Economics with dbt
- Joins daily multi-cloud Compute, Database, and Storage spend with **Daily Active Users (DAU)** and **API call shares**.
- Outputs executive unit metrics:
  - **Avg Cost / Active User** (`~$6.31 / DAU`)
  - **Avg Cost / Premium User** (`~$14.59 / Premium User`, API-weighted)
  - **Day-over-Day Unit Cost % Change** (highlights deployment spikes immediately)
- Verified with **33 passing `dbt` data quality & financial reconciliation tests** (UTC-aligned).

---

## Slide 8: ML Cost Anomaly Detection & Evaluation
- Uses `scikit-learn` **Isolation Forest** per `(provider, service_category)` with a `+30%` baseline median guard to prevent false dips.
- Automatically catches the injected Day-18 AWS EC2 deployment spike and writes alerts to `marts.mart_cost_anomalies`, JSON, and optional HTTP webhooks.
- Evaluated on a 60-day labeled benchmark (`src/analytics/evaluate_model.py`) with automated Precision, Recall, and F1 reporting.

---

## Slide 9: Interactive Executive Dashboard (React + FastAPI)
- **Global Filters:** Filter dynamically by Cloud Provider (`AWS`, `Azure`) and `BusinessUnit` (`Platform`, `Data-AI`, `Customer-App`, `Shared-Services`).
- **Visualizations:**
  - 6 KPI Cards + **5-Level Sankey Diagram** (`Total Spend → Cloud → BU → Service → Cost/Unit`)
  - **Daily Multi-Cloud Spend Trend** & **Spend Waterfall Bridge**
  - **Unit Economics Trend** + **Isolation Forest Anomaly Alerts Table** + **CSV Export**

---

## Slide 10: Conclusion & Key Takeaways
- **Single-Command Reproducibility:** `python -m src.pipeline.run_all` executes ingestion, normalization, `dbt`, and anomaly detection end-to-end.
- **Quality Assurance:** Backed by **33 `dbt` tests**, **13+ `pytest` tests**, and production Vite frontend builds.
- **Business Value:** Transforms raw multi-cloud bills into real-time unit profitability and automated cost governance.
