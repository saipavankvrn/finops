with source as (
    select * from {{ source('focus_raw', 'billing') }}
),

staged as (
    select
        ResourceId as resource_id,
        ProviderName as provider_name,
        PublisherName as publisher_name,
        BillingAccountId as billing_account_id,
        BillingAccountName as billing_account_name,
        SubAccountId as account_id,
        SubAccountName as account_name,
        RegionId as region_id,
        ServiceCategory as service_category,
        ServiceName as service_name,
        ChargeCategory as charge_category,
        BusinessUnit as business_unit,
        BillingCurrency as billing_currency,
        cast(timezone('UTC', ChargePeriodStart) as date) as charge_date,
        date_trunc('month', timezone('UTC', ChargePeriodStart)) as billing_month,
        ChargePeriodStart as charge_period_start,
        ChargePeriodEnd as charge_period_end,
        cast(BilledCost as double) as billed_cost,
        cast(EffectiveCost as double) as effective_cost,
        round(cast(BilledCost as double) - cast(EffectiveCost as double), 6) as discount_savings,
        cast(ConsumedQuantity as double) as consumed_quantity,
        ConsumedUnit as consumed_unit
    from source
)

select * from staged
