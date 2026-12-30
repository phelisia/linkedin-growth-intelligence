-- One row per metric date in each source snapshot.
WITH source AS (

    SELECT *
    FROM {{ source('raw', 'linkedin_follower_history') }}

),

renamed AS (

    SELECT snapshot_date, metric_date, new_followers
    FROM source

)

SELECT *
FROM renamed
