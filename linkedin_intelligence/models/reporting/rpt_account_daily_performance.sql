-- One metric date per source snapshot.
WITH engagement AS (
    SELECT snapshot_date, metric_date, daily_impressions, daily_engagements, daily_engagement_rate
    FROM {{ ref('fct_daily_engagement') }}
),
followers AS (
    SELECT snapshot_date, metric_date, daily_new_followers
    FROM {{ ref('fct_follower_history') }}
),
combined_daily AS (
    SELECT
        COALESCE(e.snapshot_date, f.snapshot_date) AS snapshot_date,
        COALESCE(e.metric_date, f.metric_date) AS metric_date,
        e.daily_impressions, e.daily_engagements, e.daily_engagement_rate,
        f.daily_new_followers
    FROM engagement AS e
    FULL OUTER JOIN followers AS f
      ON e.snapshot_date = f.snapshot_date
     AND e.metric_date = f.metric_date
)
SELECT
    c.snapshot_date, c.metric_date, d.calendar_year, d.calendar_month,
    d.month_name, d.weekday_name, d.is_weekend,
    c.daily_impressions, c.daily_engagements, c.daily_engagement_rate, c.daily_new_followers
FROM combined_daily AS c
LEFT JOIN {{ ref('dim_date') }} AS d ON c.metric_date = d.date_day
