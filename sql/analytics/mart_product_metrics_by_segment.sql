CREATE OR REPLACE VIEW
  `linguaflow-analytics.analytics.mart_product_metrics_by_segment` AS

WITH user_metrics AS (
  SELECT
    a.user_id,
    a.country,
    a.platform,
    a.app_version,
    a.acquisition_channel,
    a.started_onboarding,
    a.completed_onboarding,
    a.is_activated,
    r.is_eligible_d1,
    r.retained_d1,
    r.is_eligible_d7,
    r.retained_d7,
    r.is_eligible_d30,
    r.retained_d30

  FROM
    `linguaflow-analytics.analytics.fct_user_activation` AS a

  JOIN
    `linguaflow-analytics.analytics.fct_user_retention` AS r

    USING (user_id)
),

expanded_segments AS (
  SELECT
    u.*,
    segment.segment_type,
    segment.segment_value

  FROM user_metrics AS u

  CROSS JOIN UNNEST([
    STRUCT(
      'country' AS segment_type,
      u.country AS segment_value
    ),

    STRUCT(
      'platform' AS segment_type,
      u.platform AS segment_value
    ),

    STRUCT(
      'app_version' AS segment_type,
      u.app_version AS segment_value
    ),

    STRUCT(
      'acquisition_channel' AS segment_type,
      u.acquisition_channel AS segment_value
    ),

    STRUCT(
      'platform_app_version' AS segment_type,
      CONCAT(
        u.platform,
        ' | ',
        u.app_version
      ) AS segment_value
    )
  ]) AS segment
)

SELECT
  segment_type,
  segment_value,

  COUNT(*) AS installed_users,

  COUNTIF(started_onboarding)
    AS onboarding_started_users,

  COUNTIF(completed_onboarding)
    AS onboarding_completed_users,

  SAFE_DIVIDE(
    COUNTIF(completed_onboarding),
    COUNTIF(started_onboarding)
  ) AS onboarding_completion_rate,

  COUNTIF(is_activated)
    AS activated_users,

  SAFE_DIVIDE(
    COUNTIF(is_activated),
    COUNT(*)
  ) AS activation_rate,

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

FROM expanded_segments

GROUP BY
  segment_type,
  segment_value;