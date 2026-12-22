# FinOpsFlow Architecture & Mid-Review Verification

## 1. End-to-End Data Flow

```mermaid
flowchart LR
    A["Mock Billing Generator<br/>(AWS CUR & Azure Billing)"] --> B["Local Raw Parquet<br/>(data/raw/*.parquet)"]
    B --> C["DuckDB Raw Tables<br/>(raw.aws_cur, raw.azure_billing)"]
    B --> D["FOCUS 1.0 Mappers<br/>(aws_mapper.py, azure_mapper.py)"]
    D --> E["Cross-Cloud Parity Audit<br/>(audit_focus.py)"]
    E --> F["Unified FOCUS 1.0<br/>(focus.billing)"]
    G["DAU Telemetry Generator<br/>(generate_dau.py)"] --> H["raw.daily_active_users"]
    F --> I["dbt Staging Views<br/>(stg_focus_billing, stg_daily_active_users)"]
    H --> I
    I --> J["dbt Analytics Marts<br/>(mart_daily_cloud_spend, mart_monthly_cloud_spend, mart_unit_economics)"]
```

## 2. Warehouse Schema Design (`data/finops.duckdb`)

| Schema | Object | Type | Purpose |
| :--- | :--- | :--- | :--- |
| `raw` | `raw.aws_cur` | Table | Raw AWS Cost & Usage Report records |
| `raw` | `raw.azure_billing` | Table | Raw Azure Cost Management records |
| `raw` | `raw.daily_active_users` | Table | Daily Free/Premium DAU and API volumes |
| `focus` | `focus.billing` | Table | Unified 22-column FOCUS 1.0 records (AWS + Azure) |
| `focus` | `focus.stg_focus_billing` | View | UTC-normalized FOCUS billing with `discount_savings` |
| `focus` | `focus.stg_daily_active_users` | View | Typed DAU telemetry with `premium_api_share` |
| `marts` | `marts.mart_daily_cloud_spend` | Table | Daily spend by Provider, Account, ServiceCategory, BusinessUnit |
| `marts` | `marts.mart_monthly_cloud_spend` | Table | Monthly executive spend rollup |
| `marts` | `marts.mart_unit_economics` | Table | Daily Cost per Active User, Cost per Premium User & DoD % change |

## 3. Mid-Review Audit Verification

1. **Normalization Audit (`python -m src.focus.audit_focus`):**
   - Enforces identical 22-column FOCUS 1.0 PyArrow schema across AWS and Azure.
   - Proves `Amazon Elastic Compute Cloud` (AWS EC2) and `Virtual Machines` (Azure VM) map identically into `ServiceCategory = Compute`.
2. **Sub-Second 10M-Row OLAP Benchmark (`python -m src.benchmarks.benchmark_10m --rows 10000000`):**
   - Queries `SUM(EffectiveCost)` grouped by month across `10,000,000` rows in **327.3 ms** warm latency (target `< 1,000 ms`). See [benchmark_results.md](benchmark_results.md).
3. **Automated Quality & Financial Reconciliation (`dbt test` & `pytest`):**
   - Verifies non-negative costs, valid FOCUS categories, 100% UTC date join coverage between cloud billing and DAU telemetry, and zero-dollar discrepancy between staging and mart totals.

## 4. Single-Command Execution

```bash
python -m src.pipeline.run_all
```
