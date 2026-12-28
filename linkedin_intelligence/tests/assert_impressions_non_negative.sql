select *
from {{ ref('stg__linkedin_post_analytics') }}
where impressions < 0
