-- One account snapshot per reporting period.
WITH account_snapshots AS (
    SELECT snapshot_date, period_start, period_end, overall_impressions, overall_reach,
           total_followers, source_file, loaded_at
    FROM {{ ref('fct_account_snapshot') }}
)
SELECT
    a.snapshot_date AS "Snapshot Date",
    d.calendar_year AS "Snapshot Year",
    d.calendar_month AS "Snapshot Month",
    a.period_start AS "Period Start",
    a.period_end AS "Period End",
    a.overall_impressions AS "Overall Impressions",
    a.overall_reach AS "Overall Reach",
    a.total_followers AS "Total Followers",
    a.source_file AS "Source File",
    a.loaded_at AS "Loaded At"
FROM account_snapshots AS a
LEFT JOIN {{ ref('dim_date') }} AS d ON a.snapshot_date = d.date_day
