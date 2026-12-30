-- One row per metric date in each source snapshot.
WITH source AS (

    SELECT *
    FROM {{ source('raw', 'linkedin_daily_engagement') }}

),

renamed AS (

    SELECT snapshot_date, metric_date, impressions, engagements
    FROM source

)

SELECT *
FROM renamed
