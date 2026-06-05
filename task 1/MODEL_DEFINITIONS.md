## gold.fct_artifact_event

**Description:** Artifact events (downloads, uploads, deletes).

**Grain:** One row per artifact event

**Serves use cases:** Artifact usage; User & pipeline activity (partial)

### Key columns

| Column              | Type | Key | Description                      |
|---------------------|------|-----|----------------------------------|
| event_id            | VARCHAR(64) | PK | Unique event id                  |
| artifact_id         | VARCHAR(128) | | Artifact id                      |
| event_ts            | TIMESTAMP | | Event timestamp                  |
| event_date          | DATE | | Event date                       |
| event_type          | VARCHAR(32) | | download, upload, delete         |
| access_channel      | VARCHAR(32) | | ui, cli, api, unknown            |
| artifact_path       | VARCHAR(256) | | Full artifact path               |
| package_key         | VARCHAR(256) | | Package id (e.g. com.example:lib) |
| package_version     | VARCHAR(64) | | Package version                  |
| artifact_size_bytes | BIGINT | | Artifact size                    |
| artifact_created_at | TIMESTAMP | | Artifact created at              |
| repository_path     | VARCHAR(256) | | Repository path:name/key         |
| user_id             | VARCHAR(128) | | User id                          |
| user_type           | VARCHAR(32) | | human, ci_bot, etc               |


## gold.fct_user_activity

**Description:** user and pipeline activity

**Grain:** One row per user per day

**Serves use cases:** user × day (trends, users activity)

### Key columns

| Column | Type | Key | Description |
|--------|------|-----|-------------|
| activity_date | DATE | PK | Calendar date |
| user_id | VARCHAR(128) | PK | User id |
| user_type | VARCHAR(32) | | human, ci_bot, service_account |
| unique_artifacts | BIGINT | | Distinct artifacts accessed |
| unique_repositories | BIGINT | | Distinct repositories accessed |
| last_request_ts | TIMESTAMP | | Last event timestamp on this day |
| first_seen_date | DATE | | First day user appeared in logs |



## gold.fct_repository_activity

**Description:** repository health: storage and traffic.

**Grain:** One row per repository per day

**Serves use cases:** Repository health; Artifact usage; storage info

### Key columns

| Column              | Type         | Key | Description                 |
|---------------------|--------------|-----|-----------------------------|
| repository_id       | VARCHAR(128) | PK    | Repository id               |
| snapshot_date       | DATE         | PK  | Calendar date               |
| owner_id            | VARCHAR(128) |     | Repository owner id         |
| repository_path     | VARCHAR(256) |     | Repository path             |
| created_at          | TIMESTAMP    |     | Repository created at       |
| storage_type        | VARCHAR(32)  |     | Storage used eg.S3, etc     |
| storage_link        | VARCHAR(256) |     | Storage path                |
| storage_bytes_used  | BIGINT       |     | Storage used on this date   |
| storage_bytes_delta | BIGINT       |     | Day-over-day storage change |

---

## gold.fct_package_adoption_activity

**Description:** package adoption and trend signals.

**Grain:** One row per package per repository per day

**Serves use cases:** Package adoption trends

### Key columns

| Column             | Type | Key | Description |
|--------------------|------|----|-------------|
| activity_date      | DATE | PK | Calendar date |
| repo_id            | VARCHAR(128) | PK | Repository id (links to fct_repository_activity) |
| package_key        | VARCHAR(256) | PK | Package id (e.g. com.example:lib, churn-model) |
| package_type       | VARCHAR(32) | | docker, ml_model, generic |
| download_count     | BIGINT | | Downloads on this day |
| unique_downloaders | BIGINT | | Distinct downloaders on this day |
| package_create_at  | DATE | | Calendar date |


### Assumptions

- `path` max length 256 is sufficient for typical artifact paths in this environment.
- Artifactory stores **artifacts**: files such as ML model binaries, model metadata, and experiment reproduction bundles (configs, scripts).Datasets/ images/ are saved in S3 or somewhere else
- Event source of truth: Artifactory access logs → `core.fct_artifact_event`.
- `user_type` is derived in ETL from user id / user agent patterns
- storage metrics live in `fct_repository_activity`.
- Weekly/monthly package adoption = aggregate `fct_package_adoption_activity` by `activity_date` range.
- `repo_id` in package adoption is mapped from `repository_path` in access logs via repository lookup in ETL.
- if user_id like git../jenkins.. we consider it as bot


## Source → Gold mapping summary
| source | Gold model | Mapped? | Key columns                                 |
|--------|------------|---------|---------------------------------------------|
| artifactory_access_logs | fct_artifact_event | **Yes** | all columns incl. event_type, access_channel |
| snowplow_events | fct_artifact_event | **yes** | access_channel (ui/api), event_id    |
| storage_snapshots | fct_repository_activity | **Yes** | repository_id, snapshot_date, storage_*     |
| fct_artifact_event | fct_user_activity | **Yes** | user_id, activity_date, aggregates          |
| fct_artifact_event | fct_package_adoption_activity | **Yes** | package_key, repo_id, activity_date         |
