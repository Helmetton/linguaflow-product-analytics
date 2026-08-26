CREATE OR REPLACE VIEW
  `linguaflow-analytics.analytics.mart_engagement_daily` AS

WITH date_spine AS (
  SELECT
    metric_date

  FROM UNNEST(
    GENERATE_DATE_ARRAY(
      (
        SELECT MIN(activity_date)
        FROM `linguaflow-analytics.analytics.fct_user_activity_daily`
      ),
      (
        SELECT MAX(activity_date)
        FROM `linguaflow-analytics.analytics.fct_user_activity_daily`
      )
    )
  ) AS metric_date
),

daily_metrics AS (
  SELECT
    d.metric_date,

    COUNT(
      DISTINCT IF(
        f.activity_date = d.metric_date,
        f.user_id,
        NULL
      )
    ) AS dau,

    COUNT(
      DISTINCT IF(
        f.activity_date >= DATE_SUB(
          d.metric_date,
          INTERVAL 6 DAY
        ),
        f.user_id,
        NULL
      )
    ) AS wau,

    COUNT(DISTINCT f.user_id)
      AS mau

  FROM date_spine AS d

  LEFT JOIN
    `linguaflow-analytics.analytics.fct_user_activity_daily` AS f

    ON f.activity_date BETWEEN
      DATE_SUB(d.metric_date, INTERVAL 29 DAY)
      AND d.metric_date

  GROUP BY
    d.metric_date
)

SELECT
  metric_date,
  dau,
  wau,
  mau,

  SAFE_DIVIDE(dau, mau)
    AS stickiness

FROM daily_metrics;