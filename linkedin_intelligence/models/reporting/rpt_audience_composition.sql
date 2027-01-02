-- One audience category per dimension and snapshot.
WITH audience AS (
    SELECT snapshot_date, dimension, category, percentage_text, percentage, is_less_than
    FROM {{ ref('fct_audience_demographics') }}
)
SELECT
    a.snapshot_date AS "Snapshot Date",
    d.calendar_year AS "Calendar Year",
    d.calendar_month AS "Calendar Month",
    a.dimension AS "Dimension",
    a.category AS "Category",
    a.percentage_text AS "Percentage Text",
    a.percentage AS "Percentage",
    a.is_less_than AS "Is Less Than"
FROM audience AS a
LEFT JOIN {{ ref('dim_date') }} AS d ON a.snapshot_date = d.date_day
