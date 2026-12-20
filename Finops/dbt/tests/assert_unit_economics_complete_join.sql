-- Fails if any billing date in mart_daily_cloud_spend has no matching DAU telemetry.
with spend_days as (
    select distinct charge_date
    from {{ ref('mart_daily_cloud_spend') }}
),
unit_days as (
    select distinct charge_date
    from {{ ref('mart_unit_economics') }}
)

select s.charge_date
from spend_days s
left join unit_days u
    on s.charge_date = u.charge_date
where u.charge_date is null
