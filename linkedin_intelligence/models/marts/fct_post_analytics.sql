-- LinkedIn Growth Intelligence
-- Model: fact_post_analytics
-- Layer: Mart fact
-- Grain: One current analytics observation per post
-- Key: post_id

WITH post_performance AS (

    SELECT
        analytics_post_id,
        post_id,
        post_content,
        publication_date,
        analytics_collected_at,
        timestamp_source,
        impressions,
        reach,
        reactions,
        comments,
        reposts,
        saves,
        sends,
        followers_gained,
        profile_viewers,
        total_interactions,
        total_deeper_engagements,
        interaction_rate_by_impressions,
        deeper_engagement_rate_by_impressions,
        interaction_rate_by_reach,
        deeper_engagement_rate_by_reach,
        follower_acquisition_rate_by_impressions,
        follower_acquisition_rate_by_reach,
        profile_viewer_rate_by_impressions,
        profile_viewer_rate_by_reach
    FROM {{ ref('int_linkedin_post_performance') }}

),

eligible_analytics AS (

    SELECT *
    FROM post_performance
    WHERE analytics_post_id IS NOT NULL

)

SELECT
    post_id,
    post_content,
    publication_date,
    analytics_collected_at,
    timestamp_source,
    impressions,
    reach,
    reactions,
    comments,
    reposts,
    saves,
    sends,
    followers_gained,
    profile_viewers,
    total_interactions,
    total_deeper_engagements,
    interaction_rate_by_impressions,
    deeper_engagement_rate_by_impressions,
    interaction_rate_by_reach,
    deeper_engagement_rate_by_reach,
    follower_acquisition_rate_by_impressions,
    follower_acquisition_rate_by_reach,
    profile_viewer_rate_by_impressions,
    profile_viewer_rate_by_reach
FROM eligible_analytics
