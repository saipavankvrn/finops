-- Fails if any staged row has an unexpected cloud provider or service category.
select
    resource_id,
    provider_name,
    service_category
from {{ ref('stg_focus_billing') }}
where provider_name not in ('AWS', 'Azure')
   or service_category not in (
       'Compute',
       'Databases',
       'Storage',
       'Networking',
       'AI and Machine Learning',
       'Analytics',
       'Management and Governance',
       'Other'
   )
