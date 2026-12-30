-- LinkedIn Growth Intelligence
-- Model: stg__linkedin_post_analytics
-- Layer: Staging
-- Grain: One current analytics record per post
-- Key: post_id

WITH source AS (

    SELECT *
    FROM {{ source('raw', 'linkedin_post_analytics') }}

),

renamed AS (

    SELECT
        post_id,
        post_url,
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
    FROM source

)

SELECT *
FROM renamed
