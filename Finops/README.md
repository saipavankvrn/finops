# FinOpsFlow: Cloud Cost Intelligence & Unit Economics Engine

**FinOpsFlow** is an end-to-end Cloud FinOps analytics engine that ingests multi-cloud billing reports (AWS Cost & Usage Reports and Azure Billing), normalizes them into the open-source **FOCUS 1.0** schema, stores them in a high-speed columnar OLAP engine (**DuckDB / ClickHouse**), computes unit economics (e.g., *Cost per Daily Active User*) via **dbt**, and detects unexpected cost spikes with anomaly alerts.

## Architecture Overview

1. **Ingestion (`src/ingestion/`)**: Generates/ingests raw multi-cloud billing exports into compressed Apache Parquet files.
2. **FOCUS 1.0 Standardization (`src/focus/`)**: Maps vendor-specific columns (e.g., AWS `lineItem/UnblendedCost`, Azure `CostInBillingCurrency`) into a single unified FOCUS 1.0 schema.
3. **OLAP Storage (`src/olap/`)**: Columnar storage in DuckDB / ClickHouse for sub-second analytical aggregations over millions of rows.
4. **Unit Economics Modeling (`dbt/`)**: Joins normalized cloud costs with Daily Active Users (DAU) telemetry to compute cost per unit.
5. **Anomaly Detection & Dashboard**: Isolation Forest cost-spike detection with webhook alerts and interactive Sankey / waterfall visualizations.

## Project Structure

```text
FinOpsFlow/
├── .gitignore
├── requirements.txt
├── README.md
├── data/
│   ├── raw/          # Generated local Parquet billing files (git-ignored)
│   └── processed/    # Unified FOCUS Parquet outputs (git-ignored)
├── src/
│   ├── __init__.py
│   ├── analytics/
│   │   ├── __init__.py
│   │   ├── anomaly_detector.py
│   │   └── evaluate_model.py
│   ├── api/
│   │   ├── __init__.py
│   │   ├── queries.py
│   │   └── app.py
│   ├── benchmarks/
│   │   ├── __init__.py
│   │   └── benchmark_10m.py
│   ├── focus/
│   │   ├── __init__.py
│   │   ├── schema.py
│   │   ├── aws_mapper.py
│   │   ├── azure_mapper.py
│   │   ├── audit_focus.py
│   │   └── run_focus_pipeline.py
│   ├── ingestion/
│   │   ├── __init__.py
│   │   ├── generate_mock_billing.py
│   │   ├── generate_dau.py
│   │   └── load_raw_olap.py
│   └── olap/
│       ├── __init__.py
│       └── db_setup.py
│   └── pipeline/
│       ├── __init__.py
│       └── run_all.py
├── sql/
│   └── verify_focus.sql
├── dbt/
│   ├── dbt_project.yml
│   ├── profiles.yml
│   ├── macros/
│   │   └── generate_schema_name.sql
│   ├── models/
│   │   ├── sources.yml
│   │   ├── staging/
│   │   │   ├── schema.yml
│   │   │   ├── stg_focus_billing.sql
│   │   │   └── stg_daily_active_users.sql
│   │   └── marts/
│   │       ├── schema.yml
│   │       ├── mart_daily_cloud_spend.sql
│   │       ├── mart_monthly_cloud_spend.sql
│   │       └── mart_unit_economics.sql
│   └── tests/
│       ├── assert_non_negative_costs.sql
│       ├── assert_valid_focus_categories.sql
│       ├── assert_mart_matches_staging_total.sql
│       └── assert_unit_economics_complete_join.sql
├── tests/            # Automated validation tests
│   ├── test_olap_ingestion.py
│   ├── test_aws_focus_mapper.py
│   ├── test_cross_cloud_focus.py
│   ├── test_unified_focus_pipeline.py
│   ├── test_benchmark_10m.py
│   ├── test_dau_ingestion.py
│   ├── test_end_to_end_pipeline.py
│   ├── test_anomaly_detector.py
│   ├── test_model_evaluation.py
│   ├── test_api.py
│   └── test_docs_deliverables.py
├── docker-compose.yml # Optional local ClickHouse server
├── frontend/         # React + Vite FinOps Dashboard
│   ├── package.json
│   ├── vite.config.js
│   └── src/
│       ├── App.jsx
│       ├── api/client.js
│       └── components/
│           ├── KpiGrid.jsx
│           ├── PlotlyChart.jsx
│           ├── SankeyDiagram.jsx
│           ├── SpendCharts.jsx
│           ├── UnitEconomicsChart.jsx
│           └── AnomalyLedger.jsx
└── docs/
    ├── architecture.md
    ├── benchmark_results.md
    ├── demo_script.md
    ├── model_evaluation.md
    ├── presentation_deck.md
    └── project_report.md
```

## Setup & Daily Run Commands

```bash
python -m venv .venv
# Windows cmd:
.venv\Scripts\activate
pip install -r requirements.txt

# Day 1: Generate mock AWS CUR & Azure billing Parquet datasets
python -m src.ingestion.generate_mock_billing --rows 50000

# Day 2: Initialize DuckDB OLAP schemas & load raw Parquet files
python -m src.olap.db_setup
python -m src.ingestion.load_raw_olap

# Day 3: Normalize AWS CUR into FOCUS 1.0 schema
python -m src.focus.aws_mapper

# Day 4: Normalize Azure billing & run cross-cloud FOCUS 1.0 audit
python -m src.focus.azure_mapper
python -m src.focus.audit_focus

# Day 5: Run unified multi-cloud FOCUS pipeline & load DuckDB focus.billing
python -m src.focus.run_focus_pipeline

# Day 6 & Day 7: Validate dbt connection, build staging & mart models, and run dbt tests
dbt debug --project-dir dbt --profiles-dir dbt
dbt run --project-dir dbt --profiles-dir dbt
dbt test --project-dir dbt --profiles-dir dbt

# Day 8: Run 10M-row monthly EffectiveCost OLAP performance benchmark (< 1s)
python -m src.benchmarks.benchmark_10m --rows 10000000

# Day 9: Generate Daily Active Users telemetry & rebuild dbt unit economics mart
python -m src.ingestion.generate_dau
dbt run --project-dir dbt --profiles-dir dbt
dbt test --project-dir dbt --profiles-dir dbt

# Day 10: Run the entire FinOpsFlow pipeline in a single command
python -m src.pipeline.run_all

# Day 11: Detect cloud spend anomalies with Isolation Forest
python -m src.analytics.anomaly_detector

# Model evaluation report (Precision / Recall / F1 across contamination settings)
python -m src.analytics.evaluate_model

# Day 12: Start the FastAPI backend serving DuckDB FinOps marts
uvicorn src.api.app:app --reload --port 8000

# Day 13: Install & run the React + Vite dashboard (in a second terminal)
cd frontend
npm.cmd install
npm.cmd run dev

# Run Python unit & integration tests
pytest -v
```
