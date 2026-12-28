-- One account snapshot per reporting period.
WITH account_snapshots AS (
    SELECT snapshot_date, period_start, period_end, overall_impressions, overall_reach,
           total_followers, source_file, loaded_at
    FROM {{ ref('fct_account_snapshot') }}
)
SELECT a.snapshot_date, d.calendar_year AS snapshot_year, d.calendar_month AS snapshot_month,
       a.period_start, a.period_end, a.overall_impressions, a.overall_reach,
       a.total_followers, a.source_file, a.loaded_at
FROM account_snapshots AS a
LEFT JOIN {{ ref('dim_date') }} AS d ON a.snapshot_date = d.date_day
