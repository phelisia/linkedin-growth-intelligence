select *
from {{ ref('stg__linkedin_post_analytics') }}
where saves < 0
