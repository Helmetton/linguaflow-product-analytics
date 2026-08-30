WITH settings AS (
  SELECT
    TIMESTAMP '2026-08-01 00:00:00+00'
      AS observation_end_exclusive
),

assignments AS (
  SELECT
    experiment_id,
    user_id,
    variant,
    assigned_at_utc,
    assigned_date,
    eligibility_reason,
    is_treatment

  FROM {{ ref('stg_experiment_assignments') }}
),

population AS (
  SELECT
    a.experiment_id,
    a.user_id,
    a.variant,
    a.assigned_at_utc,
    a.assigned_date,
    a.eligibility_reason,
    a.is_treatment,

    u.install_date,
    u.country,
    u.platform,
    u.app_version,
    u.acquisition_channel,
    u.campaign_id,
    u.language_selected,
    u.is_organic

  FROM assignments AS a

  JOIN {{ ref('stg_users') }} AS u
    USING (user_id)
),

subscription_outcomes AS (
  SELECT
    a.experiment_id,
    a.user_id,

    MIN(
      IF(
        s.event_type = 'trial_started'
        AND s.event_timestamp_utc
          < TIMESTAMP_ADD(
            a.assigned_at_utc,
            INTERVAL 7 DAY
          ),
        s.event_timestamp_utc,
        NULL
      )
    ) AS first_trial_started_at_utc,

    MIN(
      IF(
        s.event_type = 'charge'
        AND s.payment_status = 'succeeded',
        s.event_timestamp_utc,
        NULL
      )
    ) AS first_charge_at_utc,

    COUNTIF(
      s.event_type = 'trial_started'
      AND s.event_timestamp_utc
        < TIMESTAMP_ADD(
          a.assigned_at_utc,
          INTERVAL 7 DAY
        )
    ) > 0 AS trial_started_7d,

    COUNTIF(
      s.event_type = 'charge'
      AND s.payment_status = 'succeeded'
    ) > 0 AS paid_converted_30d,

    SUM(
      IF(
        s.event_type IN ('charge', 'renewal')
        AND s.payment_status = 'succeeded',
        s.amount_usd,
        0
      )
    ) AS gross_revenue_30d_usd,

    SUM(
      IF(
        s.event_type = 'refund'
        AND s.payment_status = 'succeeded',
        s.amount_usd,
        0
      )
    ) AS refund_amount_30d_usd,

    SUM(
      IF(
        s.payment_status = 'succeeded',
        s.signed_amount_usd,
        0
      )
    ) AS net_revenue_30d_usd,

    COUNTIF(
      s.event_type = 'cancelled'
    ) > 0 AS cancelled_30d,

    COUNTIF(
      s.event_type = 'refund'
      AND s.payment_status = 'succeeded'
    ) > 0 AS refunded_30d

  FROM assignments AS a

  LEFT JOIN {{ ref('stg_subscriptions') }} AS s
    ON a.user_id = s.user_id
    AND s.event_timestamp_utc >= a.assigned_at_utc
    AND s.event_timestamp_utc
      < TIMESTAMP_ADD(
        a.assigned_at_utc,
        INTERVAL 30 DAY
      )

  GROUP BY
    a.experiment_id,
    a.user_id
),

event_outcomes AS (
  SELECT
    a.experiment_id,
    a.user_id,

    COUNT(DISTINCT e.session_id)
      AS sessions_30d,

    COUNTIF(
      e.event_name = 'app_crashed'
    ) AS crashes_30d,

    COUNTIF(
      e.event_name IN (
        'lesson_started',
        'lesson_completed'
      )
      AND e.event_date = DATE_ADD(
        a.assigned_date,
        INTERVAL 7 DAY
      )
    ) > 0 AS retained_d7

  FROM assignments AS a

  LEFT JOIN {{ ref('stg_events') }} AS e
    ON a.user_id = e.user_id
    AND e.event_timestamp_utc >= a.assigned_at_utc
    AND e.event_timestamp_utc
      < TIMESTAMP_ADD(
        a.assigned_at_utc,
        INTERVAL 30 DAY
      )

  GROUP BY
    a.experiment_id,
    a.user_id
)

SELECT
  p.*,

  TIMESTAMP_ADD(
    p.assigned_at_utc,
    INTERVAL 7 DAY
  ) <= s.observation_end_exclusive
    AS is_eligible_7d,

  TIMESTAMP_ADD(
    p.assigned_at_utc,
    INTERVAL 30 DAY
  ) <= s.observation_end_exclusive
    AS is_eligible_30d,

  so.first_trial_started_at_utc,
  so.first_charge_at_utc,

  IF(
    TIMESTAMP_ADD(
      p.assigned_at_utc,
      INTERVAL 7 DAY
    ) <= s.observation_end_exclusive,
    so.trial_started_7d,
    NULL
  ) AS trial_started_7d,

  IF(
    TIMESTAMP_ADD(
      p.assigned_at_utc,
      INTERVAL 30 DAY
    ) <= s.observation_end_exclusive,
    so.paid_converted_30d,
    NULL
  ) AS paid_converted_30d,

  IF(
    TIMESTAMP_ADD(
      p.assigned_at_utc,
      INTERVAL 30 DAY
    ) <= s.observation_end_exclusive,
    so.gross_revenue_30d_usd,
    NULL
  ) AS gross_revenue_30d_usd,

  IF(
    TIMESTAMP_ADD(
      p.assigned_at_utc,
      INTERVAL 30 DAY
    ) <= s.observation_end_exclusive,
    so.refund_amount_30d_usd,
    NULL
  ) AS refund_amount_30d_usd,

  IF(
    TIMESTAMP_ADD(
      p.assigned_at_utc,
      INTERVAL 30 DAY
    ) <= s.observation_end_exclusive,
    so.net_revenue_30d_usd,
    NULL
  ) AS net_revenue_30d_usd,

  IF(
    TIMESTAMP_ADD(
      p.assigned_at_utc,
      INTERVAL 30 DAY
    ) <= s.observation_end_exclusive,
    so.cancelled_30d,
    NULL
  ) AS cancelled_30d,

  IF(
    TIMESTAMP_ADD(
      p.assigned_at_utc,
      INTERVAL 30 DAY
    ) <= s.observation_end_exclusive,
    so.refunded_30d,
    NULL
  ) AS refunded_30d,

  IF(
    TIMESTAMP_ADD(
      p.assigned_at_utc,
      INTERVAL 7 DAY
    ) <= s.observation_end_exclusive,
    eo.retained_d7,
    NULL
  ) AS retained_d7,

  eo.sessions_30d,
  eo.crashes_30d,

  IF(
    eo.sessions_30d > 0,
    eo.crashes_30d = 0,
    NULL
  ) AS is_crash_free_30d

FROM population AS p

CROSS JOIN settings AS s

LEFT JOIN subscription_outcomes AS so
  USING (experiment_id, user_id)

LEFT JOIN event_outcomes AS eo
  USING (experiment_id, user_id)