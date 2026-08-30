WITH variant_totals AS (
  SELECT
    experiment_id,
    variant,

    COUNT(*) AS assigned_users,

    COUNTIF(is_eligible_7d)
      AS eligible_users_7d,

    COUNTIF(is_eligible_30d)
      AS eligible_users_30d,

    COUNTIF(
      trial_started_7d IS TRUE
    ) AS trial_users_7d,

    COUNTIF(
      paid_converted_30d IS TRUE
    ) AS paid_users_30d,

    SUM(
      IF(
        is_eligible_30d,
        gross_revenue_30d_usd,
        0
      )
    ) AS gross_revenue_30d_usd,

    SUM(
      IF(
        is_eligible_30d,
        refund_amount_30d_usd,
        0
      )
    ) AS refund_amount_30d_usd,

    SUM(
      IF(
        is_eligible_30d,
        net_revenue_30d_usd,
        0
      )
    ) AS net_revenue_30d_usd,

    COUNTIF(
      retained_d7 IS TRUE
    ) AS retained_users_d7,

    COUNTIF(
      sessions_30d > 0
    ) AS users_with_sessions_30d,

    COUNTIF(
      is_crash_free_30d IS TRUE
    ) AS crash_free_users_30d,

    COUNTIF(
      paid_converted_30d IS TRUE
      AND cancelled_30d IS TRUE
    ) AS cancelled_paid_users_30d,

    COUNTIF(
      paid_converted_30d IS TRUE
      AND refunded_30d IS TRUE
    ) AS refunded_paid_users_30d

  FROM {{ ref('fct_experiment_user_outcomes') }}

  GROUP BY
    experiment_id,
    variant
)

SELECT
  experiment_id,
  variant,
  assigned_users,

  SAFE_DIVIDE(
    assigned_users,
    SUM(assigned_users) OVER (
      PARTITION BY experiment_id
    )
  ) AS assignment_share,

  eligible_users_7d,
  eligible_users_30d,

  trial_users_7d,

  SAFE_DIVIDE(
    trial_users_7d,
    eligible_users_7d
  ) AS trial_start_rate_7d,

  paid_users_30d,

  SAFE_DIVIDE(
    paid_users_30d,
    eligible_users_30d
  ) AS paid_conversion_rate_30d,

  SAFE_DIVIDE(
    paid_users_30d,
    trial_users_7d
  ) AS trial_to_paid_rate_30d,

  gross_revenue_30d_usd,
  refund_amount_30d_usd,
  net_revenue_30d_usd,

  SAFE_DIVIDE(
    net_revenue_30d_usd,
    eligible_users_30d
  ) AS net_revenue_per_user_30d_usd,

  retained_users_d7,

  SAFE_DIVIDE(
    retained_users_d7,
    eligible_users_7d
  ) AS retention_rate_d7,

  users_with_sessions_30d,
  crash_free_users_30d,

  SAFE_DIVIDE(
    crash_free_users_30d,
    users_with_sessions_30d
  ) AS crash_free_user_rate_30d,

  cancelled_paid_users_30d,

  SAFE_DIVIDE(
    cancelled_paid_users_30d,
    paid_users_30d
  ) AS cancellation_rate_30d,

  refunded_paid_users_30d,

  SAFE_DIVIDE(
    refunded_paid_users_30d,
    paid_users_30d
  ) AS refund_rate_30d

FROM variant_totals