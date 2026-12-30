-- One demographic category per dimension and source snapshot.
WITH source AS (

    SELECT *
    FROM {{ source('raw', 'linkedin_audience_demographics') }}

),

renamed AS (

    SELECT snapshot_date, dimension, category, percentage_text, percentage, is_less_than
    FROM source

)

SELECT *
FROM renamed
