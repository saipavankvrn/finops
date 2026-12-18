-- Monthly cloud spend rollup by Provider and ServiceCategory.
select
    billing_month,
    provider_name,
    service_category,
    sum(line_item_count) as total_line_items,
    round(sum(total_billed_cost), 2) as total_billed_cost,
    round(sum(total_effective_cost), 2) as total_effective_cost,
    round(sum(total_discount_savings), 2) as total_discount_savings
from {{ ref('mart_daily_cloud_spend') }}
group by
    billing_month,
    provider_name,
    service_category
