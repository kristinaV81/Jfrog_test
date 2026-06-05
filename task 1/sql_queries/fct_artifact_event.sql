-- =============================================================================
-- Config to create table in Redshift
-- =============================================================================

{{ config(
    materialized='incremental',
    unique_key='event_id',
    dist='repository_path',
    sort=['event_date', 'event_ts'],
    tags=['gold', 'artifactory']
) }}

-- =============================================================================
-- Read raw data
-- =============================================================================

with source_events as (

    select
        log_id                                      as event_id,
        event_timestamp                             as event_ts,
        cast(event_timestamp as date)               as event_date,
        lower(action)                               as event_type,
        artifact_path,
        package_key,
        package_version,
        repository_path,
        user_id,
        artifact_id,
        artifact_size_bytes,
        artifact_created_at,
        user_agent

    from {{ ref('stg_artifactory_access_logs') }}

    where lower(action) in ('download', 'upload', 'delete')

    {% if is_incremental() %}
      -- INCREMENTAL FILTER
      -- when we run several times -> we add only new events
      and event_timestamp > (select max(event_ts) from {{ this }})
    {% endif %}

),


-- =============================================================================
-- Add necessary columns
-- =============================================================================

artifact_events as (

    select
        event_id,
        artifact_id,
        event_ts,
        event_date,
        event_type,
        artifact_path,
        package_key,
        package_version,
        artifact_size_bytes,
        artifact_created_at,
        repository_path,
        user_id,

        -- for example user_type from user_id / user_agent
        case
            when user_id is null
                then 'anonymous'
            when user_id ilike '%jenkins%'
              or user_id ilike '%github-actions%'
              or user_id ilike '%gitlab-ci%'
                then 'ci_bot'
            else 'human'
        end                                         as user_type

    from source_events

)


-- =============================================================================
-- FINAL SELECT
-- =============================================================================

select
    event_id,
    artifact_id,
    event_ts,
    event_date,
    event_type,
    artifact_path,
    package_key,
    package_version,
    artifact_size_bytes,
    artifact_created_at,
    repository_path,
    user_id,
    user_type

from artifact_events
