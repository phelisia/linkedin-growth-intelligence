-- One account snapshot per reporting period.
WITH source AS (

    SELECT *
    FROM {{ source('raw', 'linkedin_aggregate_snapshots') }}

),

renamed AS (

    SELECT snapshot_date, period_start, period_end, overall_impressions, overall_reach,
           total_followers, source_file, loaded_at
    FROM source

)

SELECT *
FROM renamed
