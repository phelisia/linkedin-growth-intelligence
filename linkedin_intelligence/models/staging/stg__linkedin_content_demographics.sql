-- One content-exposed demographic category per dimension and snapshot.
WITH source AS (
    SELECT snapshot_date, dimension, category, percentage_text, percentage, is_less_than
    FROM {{ source('raw', 'linkedin_content_demographics') }}
)
SELECT snapshot_date, dimension, category, percentage_text, percentage, is_less_than
FROM source
