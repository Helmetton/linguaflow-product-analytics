CREATE OR REPLACE VIEW `linguaflow-analytics.staging.stg_users` AS

SELECT
  user_id,
  install_timestamp_utc,
  install_date,
  UPPER(TRIM(country)) AS country,
  LOWER(TRIM(platform)) AS platform,
  TRIM(device_model) AS device_model,
  TRIM(os_version) AS os_version,
  TRIM(app_version) AS app_version,
  LOWER(TRIM(acquisition_channel)) AS acquisition_channel,
  NULLIF(TRIM(campaign_id), '') AS campaign_id,
  LOWER(TRIM(language_selected)) AS language_selected,
  LOWER(TRIM(acquisition_channel)) = 'organic' AS is_organic

FROM `linguaflow-analytics.raw.users`;