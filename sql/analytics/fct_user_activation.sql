CREATE OR REPLACE VIEW
  `linguaflow-analytics.analytics.fct_user_activation` AS

WITH user_milestones AS (
  SELECT
    u.user_id,
    u.install_timestamp_utc,
    u.install_date,
    u.country,
    u.platform,
    u.app_version,
    u.acquisition_channel,
    u.campaign_id,
    u.language_selected,
    u.is_organic,

    MIN(
      IF(
        e.event_name = 'onboarding_started',
        e.event_timestamp_utc,
        NULL
      )
    ) AS onboarding_started_at_utc,

    MIN(
      IF(
        e.event_name = 'onboarding_completed',
        e.event_timestamp_utc,
        NULL
      )
    ) AS onboarding_completed_at_utc,

    MIN(
      IF(
        e.event_name = 'lesson_completed',
        e.event_timestamp_utc,
        NULL
      )
    ) AS first_lesson_completed_at_utc

  FROM
    `linguaflow-analytics.staging.stg_users` AS u

  LEFT JOIN
    `linguaflow-analytics.staging.stg_events` AS e

    ON u.user_id = e.user_id
    AND e.event_name IN (
      'onboarding_started',
      'onboarding_completed',
      'lesson_completed'
    )

  GROUP BY
    u.user_id,
    u.install_timestamp_utc,
    u.install_date,
    u.country,
    u.platform,
    u.app_version,
    u.acquisition_channel,
    u.campaign_id,
    u.language_selected,
    u.is_organic
)

SELECT
  *,

  onboarding_started_at_utc IS NOT NULL
    AS started_onboarding,

  onboarding_completed_at_utc IS NOT NULL
    AS completed_onboarding,

  first_lesson_completed_at_utc IS NOT NULL
    AS completed_first_lesson,

  TIMESTAMP_DIFF(
    first_lesson_completed_at_utc,
    install_timestamp_utc,
    MINUTE
  ) AS minutes_to_first_lesson_completion,

  COALESCE(
    onboarding_completed_at_utc BETWEEN
      install_timestamp_utc
      AND TIMESTAMP_ADD(
        install_timestamp_utc,
        INTERVAL 24 HOUR
      )

    AND first_lesson_completed_at_utc BETWEEN
      install_timestamp_utc
      AND TIMESTAMP_ADD(
        install_timestamp_utc,
        INTERVAL 24 HOUR
      )

    AND first_lesson_completed_at_utc
      >= onboarding_completed_at_utc,

    FALSE
  ) AS is_activated

FROM user_milestones;