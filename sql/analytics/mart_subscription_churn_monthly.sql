CREATE OR REPLACE VIEW
  `linguaflow-analytics.analytics.mart_subscription_churn_monthly` AS

WITH settings AS (
  SELECT
    DATE '2026-07-31'
      AS observation_end_date
),

month_spine AS (
  SELECT
    month_start

  FROM UNNEST(
    GENERATE_DATE_ARRAY(
      (
        SELECT
          DATE_TRUNC(
            DATE(MIN(first_charge_at_utc)),
            MONTH
          )

        FROM
          `linguaflow-analytics.analytics.fct_subscription_lifecycle`

        WHERE
          is_paid
      ),
      (
        SELECT
          DATE_TRUNC(
            observation_end_date,
            MONTH
          )

        FROM settings
      ),
      INTERVAL 1 MONTH
    )
  ) AS month_start
),

monthly_metrics AS (
  SELECT
    m.month_start,
    s.plan_type,

    COUNTIF(
      s.first_charge_at_utc
        < TIMESTAMP(m.month_start)

      AND (
        s.expired_at_utc IS NULL
        OR s.expired_at_utc
          > TIMESTAMP(m.month_start)
      )
    ) AS active_subscribers_at_start,

    COUNTIF(
      s.first_charge_at_utc
        < TIMESTAMP(m.month_start)

      AND (
        s.expired_at_utc IS NULL
        OR s.expired_at_utc
          > TIMESTAMP(m.month_start)
      )

      AND s.is_paid_churn

      AND s.expired_at_utc
        >= TIMESTAMP(m.month_start)

      AND s.expired_at_utc
        < TIMESTAMP(
            DATE_ADD(
              m.month_start,
              INTERVAL 1 MONTH
            )
          )
    ) AS churned_subscribers,

    COUNTIF(
      s.cancelled_at_utc
        >= TIMESTAMP(m.month_start)

      AND s.cancelled_at_utc
        < TIMESTAMP(
            DATE_ADD(
              m.month_start,
              INTERVAL 1 MONTH
            )
          )
    ) AS cancellations_recorded,

    COUNTIF(
      s.first_refund_at_utc
        >= TIMESTAMP(m.month_start)

      AND s.first_refund_at_utc
        < TIMESTAMP(
            DATE_ADD(
              m.month_start,
              INTERVAL 1 MONTH
            )
          )
    ) AS refunded_subscriptions

  FROM month_spine AS m

  CROSS JOIN
    `linguaflow-analytics.analytics.fct_subscription_lifecycle` AS s

  WHERE
    s.is_paid

  GROUP BY
    m.month_start,
    s.plan_type
)

SELECT
  month_start,
  plan_type,
  active_subscribers_at_start,
  churned_subscribers,

  SAFE_DIVIDE(
    churned_subscribers,
    active_subscribers_at_start
  ) AS monthly_churn_rate,

  cancellations_recorded,
  refunded_subscriptions

FROM monthly_metrics;