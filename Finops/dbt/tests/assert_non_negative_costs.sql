-- Fails if any staged billing row has negative EffectiveCost or BilledCost.
select
    resource_id,
    provider_name,
    billed_cost,
    effective_cost
from {{ ref('stg_focus_billing') }}
where effective_cost < 0
   or billed_cost < 0
