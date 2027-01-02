-- One content-exposed category per dimension and snapshot.
WITH content_demographics AS (
    SELECT snapshot_date, dimension, category, percentage_text, percentage, is_less_than
    FROM {{ ref('fct_content_demographics') }}
)
SELECT
    c.snapshot_date AS "Snapshot Date",
    d.calendar_year AS "Calendar Year",
    d.calendar_month AS "Calendar Month",
    c.dimension AS "Dimension",
    c.category AS "Category",
    c.percentage_text AS "Percentage Text",
    c.percentage AS "Percentage",
    c.is_less_than AS "Is Less Than"
FROM content_demographics AS c
LEFT JOIN {{ ref('dim_date') }} AS d ON c.snapshot_date = d.date_day
