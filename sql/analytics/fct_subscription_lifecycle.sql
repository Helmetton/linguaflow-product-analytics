CREATE OR REPLACE VIEW
  `linguaflow-analytics.analytics.fct_subscription_lifecycle` AS

SELECT
  subscription_id,

  ANY_VALUE(user_id)
    AS user_id,

  ANY_VALUE(plan_type)
    AS plan_type,

  MIN(
    IF(
      event_type = 'trial_started',
      event_timestamp_utc,
      NULL
    )
  ) AS trial_started_at_utc,

  MIN(
    IF(
      event_type = 'charge',
      event_timestamp_utc,
      NULL
    )
  ) AS first_charge_at_utc,

  MAX(
    IF(
      event_type IN ('charge', 'renewal'),
      event_timestamp_utc,
      NULL
    )
  ) AS last_payment_at_utc,

  MIN(
    IF(
      event_type = 'cancelled',
      event_timestamp_utc,
      NULL
    )
  ) AS cancelled_at_utc,

  MIN(
    IF(
      event_type = 'expired',
      event_timestamp_utc,
      NULL
    )
  ) AS expired_at_utc,

  MIN(
    IF(
      event_type = 'refund',
      event_timestamp_utc,
      NULL
    )
  ) AS first_refund_at_utc,

  COUNTIF(event_type = 'charge')
    AS charge_count,

  COUNTIF(event_type = 'renewal')
    AS renewal_count,

  COUNTIF(event_type = 'refund')
    AS refund_count,

  SUM(
    IF(
      event_type IN ('charge', 'renewal'),
      amount_usd,
      0
    )
  ) AS gross_revenue_usd,

  SUM(
    IF(
      event_type = 'refund',
      amount_usd,
      0
    )
  ) AS refund_amount_usd,

  SUM(signed_amount_usd)
    AS net_revenue_usd,

  COUNTIF(
    event_type IN ('charge', 'renewal')
  ) > 0 AS is_paid,

  COUNTIF(event_type = 'cancelled') > 0
    AS is_cancelled,

  COUNTIF(event_type = 'expired') > 0
    AS is_expired,

  COUNTIF(event_type = 'refund') > 0
    AS is_refunded,

  COUNTIF(
    event_type IN ('charge', 'renewal')
  ) > 0
  AND COUNTIF(event_type = 'expired') > 0
    AS is_paid_churn,

  CASE
    WHEN COUNTIF(event_type = 'expired') > 0
      THEN 'expired'

    WHEN COUNTIF(event_type = 'cancelled') > 0
      THEN 'cancelled_pending_expiry'

    WHEN COUNTIF(
      event_type IN ('charge', 'renewal')
    ) > 0
      THEN 'active_paid_at_observation_end'

    ELSE 'trial_only_at_observation_end'
  END AS lifecycle_status

FROM
  `linguaflow-analytics.staging.stg_subscriptions`

GROUP BY
  subscription_id;