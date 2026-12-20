-- Unit Economics Mart: allocates daily Compute, Database, and total cloud spend
-- across Daily Active Users (DAU) and Premium Users weighted by API usage share.

with daily_spend_by_category as (
    select
        charge_date,
        sum(case when service_category = 'Compute' then total_effective_cost else 0 end) as compute_cost,
        sum(case when service_category = 'Databases' then total_effective_cost else 0 end) as database_cost,
        sum(case when service_category not in ('Compute', 'Databases') then total_effective_cost else 0 end) as storage_and_other_cost,
        sum(total_effective_cost) as total_daily_cloud_cost
    from {{ ref('mart_daily_cloud_spend') }}
    group by charge_date
),

dau as (
    select * from {{ ref('stg_daily_active_users') }}
),

joined as (
    select
        s.charge_date,
        round(s.compute_cost, 2) as compute_cost,
        round(s.database_cost, 2) as database_cost,
        round(s.compute_cost + s.database_cost, 2) as shared_infra_cost,
        round(s.storage_and_other_cost, 2) as storage_and_other_cost,
        round(s.total_daily_cloud_cost, 2) as total_daily_cloud_cost,
        d.free_users,
        d.premium_users,
        d.total_active_users,
        d.total_api_calls,
        d.premium_api_share,
        round(s.total_daily_cloud_cost / nullif(d.total_active_users, 0), 4) as cost_per_active_user,
        round((s.compute_cost + s.database_cost) / nullif(d.total_active_users, 0), 4) as shared_infra_cost_per_user,
        round((s.total_daily_cloud_cost * d.premium_api_share) / nullif(d.premium_users, 0), 4) as cost_per_premium_user,
        round((s.total_daily_cloud_cost / nullif(d.total_api_calls, 0)) * 1000.0, 4) as cost_per_1k_api_calls
    from daily_spend_by_category s
    inner join dau d
        on s.charge_date = d.activity_date
),

with_trends as (
    select
        *,
        round(
            (
                (cost_per_active_user - lag(cost_per_active_user) over (order by charge_date))
                / nullif(lag(cost_per_active_user) over (order by charge_date), 0)
            ) * 100.0,
            2
        ) as dod_unit_cost_change_pct
    from joined
)

select * from with_trends
order by charge_date
