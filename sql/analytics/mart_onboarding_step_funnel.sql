CREATE OR REPLACE VIEW
  `linguaflow-analytics.analytics.mart_onboarding_step_funnel` AS

WITH counts AS (
  SELECT
    COUNT(
      DISTINCT IF(
        event_name = 'onboarding_started',
        user_id,
        NULL
      )
    ) AS onboarding_started_users,

    COUNT(
      DISTINCT IF(
        event_name = 'onboarding_step_completed'
        AND SAFE_CAST(
          JSON_VALUE(event_properties, '$.step_number')
          AS INT64
        ) = 1,
        user_id,
        NULL
      )
    ) AS step_1_users,

    COUNT(
      DISTINCT IF(
        event_name = 'onboarding_step_completed'
        AND SAFE_CAST(
          JSON_VALUE(event_properties, '$.step_number')
          AS INT64
        ) = 2,
        user_id,
        NULL
      )
    ) AS step_2_users,

    COUNT(
      DISTINCT IF(
        event_name = 'onboarding_step_completed'
        AND SAFE_CAST(
          JSON_VALUE(event_properties, '$.step_number')
          AS INT64
        ) = 3,
        user_id,
        NULL
      )
    ) AS step_3_users,

    COUNT(
      DISTINCT IF(
        event_name = 'onboarding_completed',
        user_id,
        NULL
      )
    ) AS onboarding_completed_users

  FROM
    `linguaflow-analytics.staging.stg_events`
),

steps AS (
  SELECT
    1 AS step_order,
    'onboarding_started' AS funnel_step,
    onboarding_started_users AS users,
    onboarding_started_users AS previous_step_users
  FROM counts

  UNION ALL

  SELECT
    2,
    'step_1_select_goal',
    step_1_users,
    onboarding_started_users
  FROM counts

  UNION ALL

  SELECT
    3,
    'step_2_select_level',
    step_2_users,
    step_1_users
  FROM counts

  UNION ALL

  SELECT
    4,
    'step_3_daily_reminder',
    step_3_users,
    step_2_users
  FROM counts

  UNION ALL

  SELECT
    5,
    'onboarding_completed',
    onboarding_completed_users,
    step_3_users
  FROM counts
)

SELECT
  step_order,
  funnel_step,
  users,

  previous_step_users - users
    AS dropped_users,

  SAFE_DIVIDE(users, previous_step_users)
    AS conversion_from_previous_step,

  1.0 - SAFE_DIVIDE(users, previous_step_users)
    AS dropoff_from_previous_step

FROM steps;