CREATE OR REPLACE VIEW
  `linguaflow-analytics.staging.stg_subscriptions` AS

SELECT
  subscription_event_id,
  subscription_id,
  user_id,
  event_timestamp_utc,
  DATE(event_timestamp_utc) AS event_date,
  LOWER(TRIM(event_type)) AS event_type,
  LOWER(TRIM(plan_type)) AS plan_type,
  amount_usd,
  UPPER(TRIM(currency)) AS currency,
  NULLIF(TRIM(related_charge_id), '') AS related_charge_id,
  NULLIF(LOWER(TRIM(payment_status)), '') AS payment_status,

  LOWER(TRIM(event_type))
    IN ('charge', 'renewal', 'refund')
    AS is_financial_event,

  CASE
    WHEN LOWER(TRIM(event_type)) IN ('charge', 'renewal')
      THEN amount_usd
    WHEN LOWER(TRIM(event_type)) = 'refund'
      THEN -amount_usd
    ELSE CAST(0 AS NUMERIC)
  END AS signed_amount_usd

FROM `linguaflow-analytics.raw.subscriptions`;