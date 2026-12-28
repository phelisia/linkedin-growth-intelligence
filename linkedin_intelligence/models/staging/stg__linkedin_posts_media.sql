-- LinkedIn Growth Intelligence
-- Model: stg_linkedin_post_media
-- Layer: Staging
-- Source: raw.linkedin_post_media
-- Grain: One row per represented post
-- Key: post_id

WITH source AS (

    SELECT
        post_id,
        content_format,
        media_count,
        confidence,
        evidence,
        needs_review,
        classified_at
    FROM {{ source('raw', 'linkedin_post_media') }}

),

final AS (

    SELECT
        post_id,
        content_format,
        media_count,
        confidence,
        evidence,
        needs_review,
        classified_at
    FROM source

)

SELECT *
FROM final