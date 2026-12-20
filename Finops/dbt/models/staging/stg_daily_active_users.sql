with source as (
    select * from {{ source('telemetry_raw', 'daily_active_users') }}
),

staged as (
    select
        cast(activity_date as date) as activity_date,
        cast(free_users as bigint) as free_users,
        cast(premium_users as bigint) as premium_users,
        cast(total_active_users as bigint) as total_active_users,
        cast(free_api_calls as bigint) as free_api_calls,
        cast(premium_api_calls as bigint) as premium_api_calls,
        cast(total_api_calls as bigint) as total_api_calls,
        round(cast(premium_api_calls as double) / nullif(total_api_calls, 0), 6) as premium_api_share
    from source
)

select * from staged
