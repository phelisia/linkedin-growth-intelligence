select *
from {{ ref('stg__linkedin_post_analytics') }}
where reactions < 0
