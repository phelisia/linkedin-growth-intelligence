-- One account snapshot per reporting period.
WITH observations AS (
    SELECT snapshot_date, period_start, period_end, overall_impressions, overall_reach,
           total_followers, source_file, loaded_at
    FROM {{ ref('stg__linkedin_aggregate_snapshots') }}
)
SELECT snapshot_date, period_start, period_end, overall_impressions, overall_reach,
       total_followers, source_file, loaded_at
FROM observations
