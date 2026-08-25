WITH reconciliation AS (

  SELECT
    1 AS table_order,
    'users' AS table_name,
    (SELECT COUNT(*) FROM `linguaflow-analytics.raw.users`)
      AS raw_rows,
    (SELECT COUNT(*) FROM `linguaflow-analytics.staging.stg_users`)
      AS staging_rows,
    0 AS expected_removed_rows

  UNION ALL

  SELECT
    2,
    'events',
    (SELECT COUNT(*) FROM `linguaflow-analytics.raw.events`),
    (SELECT COUNT(*) FROM `linguaflow-analytics.staging.stg_events`),
    (
      SELECT COUNT(*) - COUNT(DISTINCT event_id)
      FROM `linguaflow-analytics.raw.events`
    )

  UNION ALL

  SELECT
    3,
    'campaigns',
    (SELECT COUNT(*) FROM `linguaflow-analytics.raw.campaigns`),
    (SELECT COUNT(*) FROM `linguaflow-analytics.staging.stg_campaigns`),
    0

  UNION ALL

  SELECT
    4,
    'marketing_spend',
    (SELECT COUNT(*) FROM `linguaflow-analytics.raw.marketing_spend`),
    (
      SELECT COUNT(*)
      FROM `linguaflow-analytics.staging.stg_marketing_spend`
    ),
    0

  UNION ALL

  SELECT
    5,
    'experiment_assignments',
    (
      SELECT COUNT(*)
      FROM `linguaflow-analytics.raw.experiment_assignments`
    ),
    (
      SELECT COUNT(*)
      FROM `linguaflow-analytics.staging.stg_experiment_assignments`
    ),
    0

  UNION ALL

  SELECT
    6,
    'subscriptions',
    (SELECT COUNT(*) FROM `linguaflow-analytics.raw.subscriptions`),
    (
      SELECT COUNT(*)
      FROM `linguaflow-analytics.staging.stg_subscriptions`
    ),
    0
)

SELECT
  table_name,
  raw_rows,
  staging_rows,
  raw_rows - staging_rows AS removed_rows,
  expected_removed_rows,

  IF(
    staging_rows = raw_rows - expected_removed_rows,
    'PASS',
    'FAIL'
  ) AS reconciliation_status

FROM reconciliation
ORDER BY table_order;