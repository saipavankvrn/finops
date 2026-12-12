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
│   └── ingestion/
│       ├── __init__.py
│       └── generate_mock_billing.py
├── dbt/              # dbt models (upcoming)
├── tests/            # Automated validation tests (upcoming)
└── docs/             # Architecture & benchmark docs (upcoming)
```

## Day 1 Setup & Run

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Generate mock AWS CUR & Azure billing Parquet datasets
python -m src.ingestion.generate_mock_billing --rows 50000
```
