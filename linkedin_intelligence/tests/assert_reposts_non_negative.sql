select *
from {{ ref('stg__linkedin_post_analytics') }}
where reposts < 0
