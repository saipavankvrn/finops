# FinOpsFlow OLAP Performance Benchmark

Mid-Review Audit #2: Query `SUM(EffectiveCost)` grouped by month over 10 million rows in under 1 second.

## Benchmark Summary

- **Rows Queried:** `10,000,000`
- **Table Build Time:** `6222.6 ms`
- **Cold Query Latency:** `375.4 ms`
- **Warm Query Latency:** `327.3 ms`
- **Target (< 1,000 ms):** **PASSED (< 1.0s)**

## Monthly EffectiveCost Rollup

| Billing Month | Row Count | Total EffectiveCost (USD) |
| :--- | ---: | ---: |
| 2026-10 | 3,444,451 | $29,805,520.25 |
| 2026-11 | 3,333,330 | $28,916,619.75 |
| 2026-12 | 3,222,219 | $28,027,860.00 |
