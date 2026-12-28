-- One content-exposed category per dimension and snapshot.
WITH content_demographics AS (
    SELECT snapshot_date, dimension, category, percentage_text, percentage, is_less_than
    FROM {{ ref('fct_content_demographics') }}
)
SELECT c.snapshot_date, d.calendar_year, d.calendar_month, c.dimension, c.category,
       c.percentage_text, c.percentage, c.is_less_than
FROM content_demographics AS c
LEFT JOIN {{ ref('dim_date') }} AS d ON c.snapshot_date = d.date_day
