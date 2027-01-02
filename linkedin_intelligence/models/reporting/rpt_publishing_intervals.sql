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
SELECT
    post_id AS "Post ID",
    post_date AS "Post Date",
    publication_date AS "Publication Date",
    previous_post_date AS "Previous Post Date",
    EXTRACT(EPOCH FROM (post_date - previous_post_date)) / 3600.0 AS "Hours Since Previous Post"
FROM with_previous_post
