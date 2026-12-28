-- One row per calendar month within each follower source snapshot.
-- Month-over-month trend is only calculated when the prior calendar month exists.
WITH monthly_followers AS (
    SELECT
        snapshot_date,
        DATE_TRUNC('month', metric_date)::date AS month_start,
        COUNT(daily_new_followers) AS days_with_follower_data,
        SUM(daily_new_followers) AS total_new_followers,
        AVG(daily_new_followers) AS avg_daily_new_followers,
        MAX(daily_new_followers) AS max_daily_new_followers,
        MIN(daily_new_followers) AS min_daily_new_followers,
        COUNT(*) FILTER (WHERE daily_new_followers = 0) AS zero_follower_acquisition_days
    FROM {{ ref('fct_follower_history') }}
    GROUP BY snapshot_date, DATE_TRUNC('month', metric_date)::date
),
with_previous_month AS (
    SELECT
        *,
        LAG(month_start) OVER (PARTITION BY snapshot_date ORDER BY month_start) AS previous_month_start,
        LAG(avg_daily_new_followers) OVER (PARTITION BY snapshot_date ORDER BY month_start) AS previous_avg_daily_new_followers
    FROM monthly_followers
)
SELECT
    snapshot_date,
    month_start,
    days_with_follower_data,
    total_new_followers,
    avg_daily_new_followers,
    max_daily_new_followers,
    min_daily_new_followers,
    zero_follower_acquisition_days,
    CASE
        WHEN previous_month_start = (month_start - INTERVAL '1 month')::date
         AND previous_avg_daily_new_followers <> 0
        THEN 100.0 * (avg_daily_new_followers - previous_avg_daily_new_followers)
             / previous_avg_daily_new_followers
    END AS follower_acquisition_trend_pct
FROM with_previous_month
