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
    c.snapshot_date AS "Snapshot Date",
    c.metric_date AS "Metric Date",
    d.calendar_year AS "Calendar Year",
    d.calendar_month AS "Calendar Month",
    d.month_name AS "Month Name",
    d.weekday_name AS "Weekday Name",
    d.is_weekend AS "Is Weekend",
    c.daily_impressions AS "Daily Impressions",
    c.daily_engagements AS "Daily Engagements",
    c.daily_engagement_rate AS "Daily Engagement Rate",
    c.daily_new_followers AS "Daily New Followers"
FROM combined_daily AS c
LEFT JOIN {{ ref('dim_date') }} AS d ON c.metric_date = d.date_day
