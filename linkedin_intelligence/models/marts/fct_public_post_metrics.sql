-- LinkedIn Growth Intelligence
-- Model: fact_public_post_metrics
-- Layer: Mart fact
-- Grain: One row per public metrics snapshot
-- Key: metric_id

WITH public_snapshots AS (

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
    FROM {{ ref('stg__post_metrics') }}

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
FROM public_snapshots