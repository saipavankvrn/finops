-- Daily multi-cloud spend aggregation by Day, Account, and ServiceCategory.
select
    charge_date,
    billing_month,
    provider_name,
    account_id,
    account_name,
    service_category,
    business_unit,
    count(*) as line_item_count,
    round(sum(billed_cost), 4) as total_billed_cost,
    round(sum(effective_cost), 4) as total_effective_cost,
    round(sum(discount_savings), 4) as total_discount_savings,
    round(sum(consumed_quantity), 4) as total_consumed_quantity
from {{ ref('stg_focus_billing') }}
group by
    charge_date,
    billing_month,
    provider_name,
    account_id,
    account_name,
    service_category,
    business_unit
