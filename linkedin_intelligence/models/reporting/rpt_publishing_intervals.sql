-- One row per post, with the interval since its preceding observed post.
WITH posts AS (
    SELECT post_id, post_date, publication_date
    FROM {{ ref('dim_post') }}
),
with_previous_post AS (
    SELECT post_id, post_date, publication_date,
           LAG(post_date) OVER (ORDER BY post_date, post_id) AS previous_post_date
    FROM posts
)
SELECT post_id, post_date, publication_date, previous_post_date,
       EXTRACT(EPOCH FROM (post_date - previous_post_date)) / 3600.0 AS hours_since_previous_post
FROM with_previous_post
