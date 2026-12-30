-- LinkedIn Growth Intelligence
-- Model: stg_linkedin_posts
-- Layer: Staging
-- Grain: One row per LinkedIn post
-- Key: post_id

WITH source AS (

    SELECT *
    FROM {{ source('raw', 'linkedin_posts') }}

),

renamed AS (

    SELECT
        post_id,
        post_type,
        post_date,
        post_date::date AS publication_date,
        post_url,
        post_content
    FROM source

)

SELECT *
FROM renamed
