CREATE OR REPLACE VIEW
  `linguaflow-analytics.analytics.mart_onboarding_funnel` AS

WITH totals AS (
  SELECT
    COUNT(*) AS installed_users,

    COUNTIF(started_onboarding)
      AS onboarding_started_users,

    COUNTIF(completed_onboarding)
      AS onboarding_completed_users,

    COUNTIF(completed_first_lesson)
      AS first_lesson_completed_users,

    COUNTIF(is_activated)
      AS activated_users

  FROM
    `linguaflow-analytics.analytics.fct_user_activation`
)

SELECT
  1 AS step_order,
  'installed' AS funnel_step,
  installed_users AS users,
  1.0 AS conversion_from_previous_step,
  1.0 AS conversion_from_install

FROM totals

UNION ALL

SELECT
  2,
  'onboarding_started',
  onboarding_started_users,
  SAFE_DIVIDE(
    onboarding_started_users,
    installed_users
  ),
  SAFE_DIVIDE(
    onboarding_started_users,
    installed_users
  )

FROM totals

UNION ALL

SELECT
  3,
  'onboarding_completed',
  onboarding_completed_users,
  SAFE_DIVIDE(
    onboarding_completed_users,
    onboarding_started_users
  ),
  SAFE_DIVIDE(
    onboarding_completed_users,
    installed_users
  )

FROM totals

UNION ALL

SELECT
  4,
  'first_lesson_completed',
  first_lesson_completed_users,
  SAFE_DIVIDE(
    first_lesson_completed_users,
    onboarding_completed_users
  ),
  SAFE_DIVIDE(
    first_lesson_completed_users,
    installed_users
  )

FROM totals

UNION ALL

SELECT
  5,
  'activated_within_24h',
  activated_users,
  SAFE_DIVIDE(
    activated_users,
    first_lesson_completed_users
  ),
  SAFE_DIVIDE(
    activated_users,
    installed_users
  )

FROM totals;