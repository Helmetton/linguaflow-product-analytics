CREATE OR REPLACE VIEW `linguaflow-analytics.staging.stg_campaigns` AS

SELECT
  campaign_id,
  TRIM(campaign_name) AS campaign_name,
  LOWER(TRIM(acquisition_channel)) AS acquisition_channel,
  UPPER(TRIM(country)) AS country,
  LOWER(TRIM(platform)) AS platform,
  start_date,
  end_date,
  DATE_DIFF(end_date, start_date, DAY) + 1
    AS campaign_duration_days

FROM `linguaflow-analytics.raw.campaigns`;