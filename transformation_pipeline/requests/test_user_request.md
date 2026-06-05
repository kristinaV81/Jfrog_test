Create a dbt Gold model for daily package adoption by repository.

Grain:
one row per package per repository per day

Model name:
fct_package_adoption_activity

Fields:
activity_date, repo_id, package_key, package_type, download_count, unique_downloaders, package_create_at

Source:
aggregate from gold.fct_artifact_event where event_type = 'download'