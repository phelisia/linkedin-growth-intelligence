-- One content-exposed demographic category per dimension and source snapshot.
WITH observations AS (
    SELECT snapshot_date, dimension, category, percentage_text, percentage, is_less_than
    FROM {{ ref('stg__linkedin_content_demographics') }}
)
SELECT snapshot_date, dimension, category, percentage_text, percentage, is_less_than
FROM observations
