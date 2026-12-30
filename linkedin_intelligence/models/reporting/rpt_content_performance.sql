-- LinkedIn Growth Intelligence
-- Model: mart_content_performance
-- Layer: Mart
-- Grain: One row per post with an analytics record

SELECT
    f.post_id,
    d.post_date,
    d.publication_date,
    d.post_type,
    d.post_content,
    d.post_url,
    d.content_format_reporting as content_format,
    d.content_length,
    d.content_category,
    d.classification_status,
    f.impressions,
    f.reach,
    f.reactions,
    f.comments,
    f.reposts,
    f.saves,
    f.sends,
    f.total_interactions,
    f.total_deeper_engagements,
    f.followers_gained,
    f.profile_viewers,
    f.interaction_rate_by_impressions,
    f.deeper_engagement_rate_by_impressions,
    f.interaction_rate_by_reach,
    f.deeper_engagement_rate_by_reach,
    f.follower_acquisition_rate_by_impressions,
    f.follower_acquisition_rate_by_reach,
    f.profile_viewer_rate_by_impressions,
    f.profile_viewer_rate_by_reach,
    f.analytics_collected_at
FROM {{ ref('fct_post_analytics') }} AS f
INNER JOIN {{ ref('dim_post') }} AS d
    ON f.post_id = d.post_id