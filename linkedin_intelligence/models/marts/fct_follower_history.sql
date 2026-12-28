-- One row per metric date in each source snapshot.
WITH observations AS (
    SELECT snapshot_date, metric_date, new_followers AS daily_new_followers
    FROM {{ ref('stg__linkedin_follower_history') }}
)
SELECT snapshot_date, metric_date, daily_new_followers
FROM observations
