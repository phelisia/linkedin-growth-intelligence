-- LinkedIn Growth Intelligence
-- Model: stg__linkedin_post_metrics
-- Layer: Staging
-- Grain: One row per public metrics snapshot
-- Key: metric_id

WITH source AS (

    SELECT
        metric_id,
        post_id,
        collected_at,
        impressions,
        members_reached,
        reactions,
        comments,
        reposts,
        saves,
        sends,
        profile_visits,
        followers_gained,
        data_source
    FROM {{ source('raw', 'linkedin_post_metrics') }}

)

SELECT
    metric_id,
    post_id,
    collected_at,
    impressions,
    members_reached,
    reactions,
    comments,
    reposts,
    saves,
    sends,
    profile_visits,
    followers_gained,
    data_source
FROM source