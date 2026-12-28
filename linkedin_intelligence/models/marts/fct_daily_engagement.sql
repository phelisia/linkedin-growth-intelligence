-- One row per metric date in each source snapshot.
WITH observations AS (
    SELECT
        snapshot_date,
        metric_date,
        impressions AS daily_impressions,
        engagements AS daily_engagements
    FROM {{ ref('stg__linkedin_daily_engagement') }}
),
with_rate AS (
    SELECT
        snapshot_date,
        metric_date,
        daily_impressions,
        daily_engagements,
        CASE
            WHEN daily_impressions > 0 AND daily_engagements IS NOT NULL
            THEN 100.0 * daily_engagements / daily_impressions
        END AS daily_engagement_rate
    FROM observations
)
SELECT * FROM with_rate
