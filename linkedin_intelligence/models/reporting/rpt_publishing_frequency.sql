-- One row per Monday-start ISO calendar week in the observed post date range.
-- Partial first and last weeks are included and flagged.
WITH posts AS (
    SELECT post_id, publication_date
    FROM {{ ref('dim_post') }}
    WHERE publication_date IS NOT NULL
),
date_bounds AS (
    SELECT MIN(publication_date) AS first_post_date,
           MAX(publication_date) AS last_post_date
    FROM posts
),
week_spine AS (
    SELECT
        generate_series(
            DATE_TRUNC('week', first_post_date::timestamp),
            DATE_TRUNC('week', last_post_date::timestamp),
            INTERVAL '1 week'
        )::date AS week_start_date,
        first_post_date,
        last_post_date
    FROM date_bounds
)
SELECT
    w.week_start_date AS "Week Start Date",
    (w.week_start_date + INTERVAL '6 days')::date AS "Week End Date",
    COUNT(p.post_id) AS "Posts Published",
    COUNT(p.post_id) AS "Posts Per Week",
    w.first_post_date AS "Observed Period Start",
    w.last_post_date AS "Observed Period End",
    (w.week_start_date < w.first_post_date
     OR (w.week_start_date + INTERVAL '6 days')::date > w.last_post_date) AS "Is Partial Week"
FROM week_spine AS w
LEFT JOIN posts AS p
    ON p.publication_date >= w.week_start_date
   AND p.publication_date < (w.week_start_date + INTERVAL '7 days')::date
GROUP BY w.week_start_date, w.first_post_date, w.last_post_date
