-- Grain: One row per inventory post

WITH post_attributes AS (

    SELECT
        post_id,
        post_type,
        post_date,
        post_date AS publication_datetime_nairobi,
        publication_date,
        post_date_utc,
        publication_date_utc,
        post_url,
        post_content,
        content_format,
        content_format_reporting,
        media_count,
        media_confidence,
        needs_review
    FROM {{ ref('int_linkedin_post_performance') }}

),

categories AS (

    SELECT
        post_id,
        content_category,
        classification_status
    FROM {{ ref('stg__linkedin_post_categories') }}

)

SELECT
    p.post_id,
    p.post_type,
    p.post_date,
    p.publication_date,
    p.post_date_utc,
    p.publication_date_utc,
    p.post_url,
    p.post_content,
    CHAR_LENGTH(p.post_content) AS content_length,
    p.post_date_utc::time AS publication_time_utc,
    EXTRACT(HOUR FROM p.post_date_utc)::integer
        AS publication_hour_utc,

    CASE
        WHEN EXTRACT(HOUR FROM p.post_date_utc) >= 6
         AND EXTRACT(HOUR FROM p.post_date_utc) < 12
            THEN 'Morning'
        WHEN EXTRACT(HOUR FROM p.post_date_utc) >= 12
         AND EXTRACT(HOUR FROM p.post_date_utc) < 17
            THEN 'Afternoon'
        WHEN EXTRACT(HOUR FROM p.post_date_utc) >= 17
         AND EXTRACT(HOUR FROM p.post_date_utc) < 21
            THEN 'Evening'
        ELSE 'Night'
    END AS publication_time_period_utc,

    p.publication_datetime_nairobi,
    p.publication_datetime_nairobi::date AS publication_date_nairobi,
    p.publication_datetime_nairobi::time AS publication_time_nairobi,
    EXTRACT(HOUR FROM p.publication_datetime_nairobi)::integer
        AS publication_hour_nairobi,

    CASE
        WHEN p.publication_datetime_nairobi IS NULL THEN NULL
        WHEN EXTRACT(HOUR FROM p.publication_datetime_nairobi) >= 6
         AND EXTRACT(HOUR FROM p.publication_datetime_nairobi) < 12
            THEN 'Morning'
        WHEN EXTRACT(HOUR FROM p.publication_datetime_nairobi) >= 12
         AND EXTRACT(HOUR FROM p.publication_datetime_nairobi) < 17
            THEN 'Afternoon'
        WHEN EXTRACT(HOUR FROM p.publication_datetime_nairobi) >= 17
         AND EXTRACT(HOUR FROM p.publication_datetime_nairobi) < 21
            THEN 'Evening'
        ELSE 'Night'
    END AS publication_time_period_nairobi,

    p.content_format,
    p.content_format_reporting,
    p.post_content IS NOT NULL AS has_content,
    p.media_count,
    p.media_confidence,
    p.needs_review,
    c.content_category,
    c.classification_status

FROM post_attributes AS p

LEFT JOIN categories AS c
    ON p.post_id = c.post_id