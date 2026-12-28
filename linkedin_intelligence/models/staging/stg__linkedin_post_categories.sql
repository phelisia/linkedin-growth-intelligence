WITH source AS (

    SELECT
        post_id::text AS post_id,
        NULLIF(TRIM(content_category::text), '') AS content_category,
        NULLIF(TRIM(reason_code::text), '') AS reason_code,
        NULLIF(TRIM(classification_status::text), '') AS classification_status
    FROM {{ ref('linkedin_post_categories') }}

)

SELECT
    post_id,
    content_category,
    reason_code,
    classification_status
FROM source
