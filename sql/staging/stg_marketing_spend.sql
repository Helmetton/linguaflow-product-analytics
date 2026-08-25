CREATE OR REPLACE VIEW
  `linguaflow-analytics.staging.stg_marketing_spend` AS

SELECT
  spend_id,
  spend_date,
  campaign_id,
  LOWER(TRIM(acquisition_channel)) AS acquisition_channel,
  UPPER(TRIM(country)) AS country,
  LOWER(TRIM(platform)) AS platform,
  impressions,
  clicks,
  installs,
  spend_usd

FROM `linguaflow-analytics.raw.marketing_spend`;
