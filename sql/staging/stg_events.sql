CREATE OR REPLACE VIEW `linguaflow-analytics.staging.stg_events` AS

SELECT
  event_id,
  event_timestamp_utc,
  event_date,
  ingested_at_utc,
  user_id,
  session_id,
  LOWER(TRIM(event_name)) AS event_name,
  LOWER(TRIM(platform)) AS platform,
  UPPER(TRIM(country)) AS country,
  TRIM(app_version) AS app_version,
  event_properties,

  TIMESTAMP_DIFF(
    ingested_at_utc,
    event_timestamp_utc,
    SECOND
  ) AS ingestion_delay_seconds,

  TIMESTAMP_DIFF(
    ingested_at_utc,
    event_timestamp_utc,
    SECOND
  ) >= 86400 AS is_delayed_event

FROM `linguaflow-analytics.raw.events`

QUALIFY ROW_NUMBER() OVER (
  PARTITION BY event_id
  ORDER BY ingested_at_utc
) = 1;