{{ config(materialized='table', tags=['gold', 'package_adoption']) }}

-- Grain: one row per package per repository per day

with artifact_downloads as (

    select
        event_date as activity_date,
        repository_path as repo_id,
        package_key,
        cast(null as varchar(32)) as package_type,
        user_id,
        artifact_created_at
    from {{ ref('fct_artifact_event') }}
    where event_type = 'download'
      and event_date is not null
      and repository_path is not null
      and package_key is not null

),

package_adoption as (

    select
        activity_date,
        repo_id,
        package_key,
        package_type,
        count(*)::bigint as download_count,
        count(distinct user_id)::bigint as unique_downloaders,
        min(cast(artifact_created_at as date)) as package_create_at
    from artifact_downloads
    group by
        activity_date,
        repo_id,
        package_key,
        package_type

)

select
    activity_date,
    repo_id,
    package_key,
    package_type,
    download_count,
    unique_downloaders,
    package_create_at
from package_adoption
