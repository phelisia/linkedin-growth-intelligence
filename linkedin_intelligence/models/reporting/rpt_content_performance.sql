-- LinkedIn Growth Intelligence
-- Model: mart_content_performance
-- Layer: Mart
-- Grain: One row per post with an analytics record

SELECT
    f.post_id AS "Post ID",
    d.post_date AS "Post Date",
    d.publication_date AS "Publication Date",
    d.post_date_utc AS "Post Date UTC",
    d.publication_date_utc AS "Publication Date UTC",
    d.publication_datetime_nairobi AS "Publication Datetime Nairobi",
    d.publication_date_nairobi AS "Publication Date Nairobi",
    d.publication_time_nairobi AS "Publication Time Nairobi",
    d.publication_hour_nairobi AS "Publication Hour Nairobi",
    d.publication_time_period_nairobi AS "Publication Period Nairobi",
    d.post_type AS "Post Type",
    d.post_content AS "Post Content",
    d.post_url AS "Post URL",
    d.content_format_reporting as "Content Format",
    d.content_length AS "Content Length",
    d.content_category AS "Content Category",
    d.classification_status AS "Classification Status",
    f.impressions AS "Impressions",
    f.reach AS "Reach",
    f.reactions AS "Reactions",
    f.comments AS "Comments",
    f.reposts AS "Reposts",
    f.saves AS "Saves",
    f.sends AS "Sends",
    f.total_interactions AS "Total Interactions",
    f.total_deeper_engagements AS "Total Deeper Engagements",
    f.followers_gained AS "Followers Gained",
    f.profile_viewers AS "Profile Viewers",
    f.interaction_rate_by_impressions AS "Interaction Rate by Impressions",
    f.deeper_engagement_rate_by_impressions AS "Deeper Engagement Rate by Impressions",
    f.interaction_rate_by_reach AS "Interaction Rate by Reach",
    f.deeper_engagement_rate_by_reach AS "Deeper Engagement Rate by Reach",
    f.follower_acquisition_rate_by_impressions AS "Follower Acquisition Rate by Impressions",
    f.follower_acquisition_rate_by_reach AS "Follower Acquisition Rate by Reach",
    f.profile_viewer_rate_by_impressions AS "Profile Viewer Rate by Impressions",
    f.profile_viewer_rate_by_reach AS "Profile Viewer Rate by Reach",
    f.analytics_collected_at AS "Analytics Collected At"
FROM {{ ref('fct_post_analytics') }} AS f
INNER JOIN {{ ref('dim_post') }} AS d
    ON f.post_id = d.post_id