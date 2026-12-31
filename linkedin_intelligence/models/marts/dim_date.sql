-- One row per calendar date across the source reporting periods.
WITH dates_in_use AS (
    SELECT publication_date AS date_day
    FROM {{ ref('int_linkedin_post_performance') }}
    WHERE publication_date IS NOT NULL
    UNION ALL
    SELECT publication_date_utc
    FROM {{ ref('int_linkedin_post_performance') }}
    WHERE publication_date_utc IS NOT NULL
    UNION ALL
    SELECT metric_date FROM {{ ref('stg__linkedin_follower_history') }}
    UNION ALL
    SELECT metric_date FROM {{ ref('stg__linkedin_daily_engagement') }}
    UNION ALL
    SELECT snapshot_date FROM {{ ref('stg__linkedin_audience_demographics') }}
    UNION ALL
    SELECT snapshot_date FROM {{ ref('stg__linkedin_content_demographics') }}
    UNION ALL
    SELECT snapshot_date FROM {{ ref('stg__linkedin_aggregate_snapshots') }}
    UNION ALL
    SELECT CAST(collected_at AT TIME ZONE 'UTC' AS date) FROM {{ ref('stg__post_metrics') }}
    UNION ALL
    SELECT CAST(collected_at AT TIME ZONE 'UTC' AS date)
    FROM {{ ref('stg__linkedin_post_analytics') }}
    WHERE collected_at IS NOT NULL
),
date_bounds AS (
    SELECT MIN(date_day) AS first_date, MAX(date_day) AS last_date
    FROM dates_in_use
),
date_spine AS (
    SELECT generate_series(first_date::timestamp, last_date::timestamp, INTERVAL '1 day')::date AS date_day
    FROM date_bounds
)
SELECT
    date_day,
    EXTRACT(YEAR FROM date_day)::integer AS calendar_year,
    EXTRACT(QUARTER FROM date_day)::integer AS calendar_quarter,
    EXTRACT(MONTH FROM date_day)::integer AS calendar_month,
    TRIM(TO_CHAR(date_day, 'Month')) AS month_name,
    EXTRACT(ISODOW FROM date_day)::integer AS weekday_number,
    TRIM(TO_CHAR(date_day, 'Day')) AS weekday_name,
    EXTRACT(ISODOW FROM date_day) IN (6, 7) AS is_weekend
FROM date_spine
