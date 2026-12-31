-- LinkedIn Growth Intelligence
-- Model: int_linkedin_post_performance
-- Layer: Intermediate
-- Grain: One row per inventory post
-- Key: post_id

WITH source_posts AS (

    SELECT
        post_id,
        post_type,
        post_date,
        publication_date,
        post_url,
        post_content
    FROM {{ ref('stg__linkedin_posts') }}

),

posts AS (

    SELECT
        post_id,
        post_type,
        post_date AS post_date_utc,
        publication_date AS publication_date_utc,
        (post_date AT TIME ZONE 'UTC') AT TIME ZONE 'Africa/Nairobi'
            AS post_date,
        ((post_date AT TIME ZONE 'UTC') AT TIME ZONE 'Africa/Nairobi')::date
            AS publication_date,
        post_url,
        post_content
    FROM source_posts

),

media AS (

    SELECT
        post_id,
         UPPER(LEFT(content_format, 1)) ||
    REPLACE(SUBSTRING(content_format, 2), '_', ' ')
        AS content_format,
        media_count,
        confidence,
        needs_review
    FROM {{ ref('stg__linkedin_posts_media') }}

),

analytics AS (

    SELECT
        post_id,
        impressions,
        reach,
        reactions,
        comments,
        reposts,
        saves,
        sends,
        followers_gained,
        profile_viewers,
        timestamp_source,
        collected_at
    FROM {{ ref('stg__linkedin_post_analytics') }}

),

joined AS (

    SELECT
        p.post_id,
        p.post_type,
        p.post_date,
        p.publication_date,
        p.post_date_utc,
        p.publication_date_utc,
        p.post_url,
        p.post_content,

        m.content_format,
        CASE
            WHEN m.post_id IS NULL THEN 'no_media_record'
            ELSE m.content_format
        END AS content_format_reporting,
        m.media_count,
        m.confidence AS media_confidence,
        m.needs_review,

        a.impressions,
        a.post_id AS analytics_post_id,
        a.reach,
        a.reactions,
        a.comments,
        a.reposts,
        a.saves,
        a.sends,
        a.followers_gained,
        a.profile_viewers,
        a.timestamp_source,
        a.collected_at AS analytics_collected_at
    FROM posts AS p
    LEFT JOIN media AS m
        ON p.post_id = m.post_id
    LEFT JOIN analytics AS a
        ON p.post_id = a.post_id

),

engagement AS (

    SELECT
        *,

        CASE
            WHEN reactions IS NOT NULL
             AND comments IS NOT NULL
             AND reposts IS NOT NULL
            THEN reactions + comments + reposts
        END AS total_interactions,

        CASE
            WHEN reactions IS NOT NULL
             AND comments IS NOT NULL
             AND reposts IS NOT NULL
             AND saves IS NOT NULL
             AND sends IS NOT NULL
            THEN reactions + comments + reposts + saves + sends
        END AS total_deeper_engagements

    FROM joined

),

rates AS (

    SELECT
        *,

        CASE
            WHEN total_interactions IS NOT NULL
             AND impressions > 0
            THEN 100.0 * total_interactions / impressions
        END AS interaction_rate_by_impressions,

        CASE
            WHEN total_deeper_engagements IS NOT NULL
             AND impressions > 0
            THEN 100.0 * total_deeper_engagements / impressions
        END AS deeper_engagement_rate_by_impressions,

        CASE
            WHEN total_interactions IS NOT NULL
             AND reach > 0
            THEN 100.0 * total_interactions / reach
        END AS interaction_rate_by_reach,

        CASE
            WHEN total_deeper_engagements IS NOT NULL
             AND reach > 0
            THEN 100.0 * total_deeper_engagements / reach
        END AS deeper_engagement_rate_by_reach,

        CASE
            WHEN followers_gained IS NOT NULL
             AND impressions > 0
            THEN 100.0 * followers_gained / impressions
        END AS follower_acquisition_rate_by_impressions,

        CASE
            WHEN followers_gained IS NOT NULL
             AND reach > 0
            THEN 100.0 * followers_gained / reach
        END AS follower_acquisition_rate_by_reach,

        CASE
            WHEN profile_viewers IS NOT NULL
             AND impressions > 0
            THEN 100.0 * profile_viewers / impressions
        END AS profile_viewer_rate_by_impressions,

        CASE
            WHEN profile_viewers IS NOT NULL
             AND reach > 0
            THEN 100.0 * profile_viewers / reach
        END AS profile_viewer_rate_by_reach

    FROM engagement

)

SELECT *
FROM rates