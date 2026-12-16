-- Verification queries for the unified FOCUS 1.0 DuckDB table (`focus.billing`)

-- 1. Spend and row count by cloud provider
SELECT
    ProviderName,
    COUNT(*) AS line_items,
    ROUND(SUM(BilledCost), 2) AS total_billed_cost,
    ROUND(SUM(EffectiveCost), 2) AS total_effective_cost
FROM focus.billing
GROUP BY ProviderName
ORDER BY total_effective_cost DESC;

-- 2. Unified multi-cloud spend by standardized ServiceCategory
SELECT
    ServiceCategory,
    COUNT(*) AS line_items,
    ROUND(SUM(EffectiveCost), 2) AS total_effective_cost
FROM focus.billing
GROUP BY ServiceCategory
ORDER BY total_effective_cost DESC;

-- 3. Spend allocation by BusinessUnit across AWS and Azure
SELECT
    BusinessUnit,
    ProviderName,
    ROUND(SUM(EffectiveCost), 2) AS total_effective_cost
FROM focus.billing
GROUP BY BusinessUnit, ProviderName
ORDER BY BusinessUnit, total_effective_cost DESC;

-- 4. Data integrity check (must return 0 invalid rows)
SELECT
    COUNT(*) AS invalid_rows
FROM focus.billing
WHERE EffectiveCost IS NULL
   OR EffectiveCost < 0
   OR ProviderName NOT IN ('AWS', 'Azure');
