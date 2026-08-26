CREATE OR REPLACE VIEW
  `linguaflow-analytics.analytics.fct_user_activity_daily` AS

SELECT
  e.event_date AS activity_date,
  e.user_id,

  u.install_date,
  u.country,
  u.platform,
  u.acquisition_channel,
  u.campaign_id,
  u.language_selected,

  COUNTIF(e.event_name = 'lesson_started')
    AS lessons_started,

  COUNTIF(e.event_name = 'lesson_completed')
    AS lessons_completed,

  COUNT(DISTINCT e.session_id)
    AS active_sessions,

  MIN(e.event_timestamp_utc)
    AS first_activity_at_utc,

  MAX(e.event_timestamp_utc)
    AS last_activity_at_utc

FROM `linguaflow-analytics.staging.stg_events` AS e

JOIN `linguaflow-analytics.staging.stg_users` AS u
  USING (user_id)

WHERE e.event_name IN (
  'lesson_started',
  'lesson_completed'
)

GROUP BY
  e.event_date,
  e.user_id,
  u.install_date,
  u.country,
  u.platform,
  u.acquisition_channel,
  u.campaign_id,
  u.language_selected;