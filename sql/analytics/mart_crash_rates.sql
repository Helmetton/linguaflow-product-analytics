CREATE OR REPLACE VIEW
  `linguaflow-analytics.analytics.mart_crash_rates` AS

SELECT
  platform,
  app_version,

  COUNT(DISTINCT session_id)
    AS sessions,

  COUNT(
    DISTINCT IF(
      event_name = 'app_crashed',
      session_id,
      NULL
    )
  ) AS crashed_sessions,

  ROUND(
    100 * SAFE_DIVIDE(
      COUNT(
        DISTINCT IF(
          event_name = 'app_crashed',
          session_id,
          NULL
        )
      ),
      COUNT(DISTINCT session_id)
    ),
    2
  ) AS session_crash_rate_pct,

  COUNT(DISTINCT user_id)
    AS users_with_sessions,

  COUNT(
    DISTINCT IF(
      event_name = 'app_crashed',
      user_id,
      NULL
    )
  ) AS users_with_crash,

  ROUND(
    100 * (
      1 - SAFE_DIVIDE(
        COUNT(
          DISTINCT IF(
            event_name = 'app_crashed',
            user_id,
            NULL
          )
        ),
        COUNT(DISTINCT user_id)
      )
    ),
    2
  ) AS crash_free_user_rate_pct

FROM
  `linguaflow-analytics.staging.stg_events`

GROUP BY
  platform,
  app_version

ORDER BY
  session_crash_rate_pct DESC;