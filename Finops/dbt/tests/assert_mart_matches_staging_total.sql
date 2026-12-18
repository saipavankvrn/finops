-- Financial reconciliation check: mart totals must match staging totals within rounding tolerance.
with staging_total as (
    select coalesce(sum(effective_cost), 0) as total_cost
    from {{ ref('stg_focus_billing') }}
),
mart_total as (
    select coalesce(sum(total_effective_cost), 0) as total_cost
    from {{ ref('mart_daily_cloud_spend') }}
)

select
    staging_total.total_cost as staging_effective_cost,
    mart_total.total_cost as mart_effective_cost,
    abs(staging_total.total_cost - mart_total.total_cost) as diff
from staging_total
cross join mart_total
where abs(staging_total.total_cost - mart_total.total_cost) > 0.05
