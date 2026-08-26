CREATE OR REPLACE VIEW
  `linguaflow-analytics.analytics.fct_user_retention` AS

WITH settings AS (
  SELECT
    DATE '2026-07-31'
      AS observation_end_date
),

activity_flags AS (
  SELECT
    u.user_id,
    u.install_date,
    u.country,
    u.platform,
    u.app_version,
    u.acquisition_channel,
    u.campaign_id,
    u.language_selected,
    u.is_organic,
    s.observation_end_date,

    COUNTIF(
      a.activity_date = DATE_ADD(
        u.install_date,
        INTERVAL 1 DAY
      )
    ) > 0 AS active_on_d1,

    COUNTIF(
      a.activity_date = DATE_ADD(
        u.install_date,
        INTERVAL 7 DAY
      )
    ) > 0 AS active_on_d7,

    COUNTIF(
      a.activity_date = DATE_ADD(
        u.install_date,
        INTERVAL 30 DAY
      )
    ) > 0 AS active_on_d30

  FROM
    `linguaflow-analytics.staging.stg_users` AS u

  CROSS JOIN settings AS s

  LEFT JOIN
    `linguaflow-analytics.analytics.fct_user_activity_daily` AS a

    ON u.user_id = a.user_id
    AND DATE_DIFF(
      a.activity_date,
      u.install_date,
      DAY
    ) IN (1, 7, 30)

  GROUP BY
    u.user_id,
    u.install_date,
    u.country,
    u.platform,
    u.app_version,
    u.acquisition_channel,
    u.campaign_id,
    u.language_selected,
    u.is_organic,
    s.observation_end_date
)

SELECT
  user_id,
  install_date,
  country,
  platform,
  app_version,
  acquisition_channel,
  campaign_id,
  language_selected,
  is_organic,
  observation_end_date,

  DATE_ADD(
    install_date,
    INTERVAL 1 DAY
  ) <= observation_end_date
    AS is_eligible_d1,

  DATE_ADD(
    install_date,
    INTERVAL 7 DAY
  ) <= observation_end_date
    AS is_eligible_d7,

  DATE_ADD(
    install_date,
    INTERVAL 30 DAY
  ) <= observation_end_date
    AS is_eligible_d30,

  IF(
    DATE_ADD(
      install_date,
      INTERVAL 1 DAY
    ) <= observation_end_date,
    active_on_d1,
    NULL
  ) AS retained_d1,

  IF(
    DATE_ADD(
      install_date,
      INTERVAL 7 DAY
    ) <= observation_end_date,
    active_on_d7,
    NULL
  ) AS retained_d7,

  IF(
    DATE_ADD(
      install_date,
      INTERVAL 30 DAY
    ) <= observation_end_date,
    active_on_d30,
    NULL
  ) AS retained_d30

FROM activity_flags;