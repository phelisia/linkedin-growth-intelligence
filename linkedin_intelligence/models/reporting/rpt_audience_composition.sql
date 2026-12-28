-- One audience category per dimension and snapshot.
WITH audience AS (
    SELECT snapshot_date, dimension, category, percentage_text, percentage, is_less_than
    FROM {{ ref('fct_audience_demographics') }}
)
SELECT a.snapshot_date, d.calendar_year, d.calendar_month, a.dimension, a.category,
       a.percentage_text, a.percentage, a.is_less_than
FROM audience AS a
LEFT JOIN {{ ref('dim_date') }} AS d ON a.snapshot_date = d.date_day
