CREATE OR REPLACE VIEW
  `linguaflow-analytics.analytics.mart_retention_cohorts` AS

SELECT
  DATE_TRUNC(
    install_date,
    WEEK(MONDAY)
  ) AS cohort_week,

  country,
  platform,
  app_version,
  acquisition_channel,

  COUNT(*) AS installed_users,

  COUNTIF(is_eligible_d1)
    AS eligible_d1_users,

  COUNTIF(retained_d1)
    AS retained_d1_users,

  SAFE_DIVIDE(
    COUNTIF(retained_d1),
    COUNTIF(is_eligible_d1)
  ) AS d1_retention,

  COUNTIF(is_eligible_d7)
    AS eligible_d7_users,

  COUNTIF(retained_d7)
    AS retained_d7_users,

  SAFE_DIVIDE(
    COUNTIF(retained_d7),
    COUNTIF(is_eligible_d7)
  ) AS d7_retention,

  COUNTIF(is_eligible_d30)
    AS eligible_d30_users,

  COUNTIF(retained_d30)
    AS retained_d30_users,

  SAFE_DIVIDE(
    COUNTIF(retained_d30),
    COUNTIF(is_eligible_d30)
  ) AS d30_retention

FROM
  `linguaflow-analytics.analytics.fct_user_retention`

GROUP BY
  cohort_week,
  country,
  platform,
  app_version,
  acquisition_channel;