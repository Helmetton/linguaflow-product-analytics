SELECT
  experiment_id,
  variant,
  COUNT(*) AS result_row_count

FROM {{ ref('mart_experiment_results') }}

GROUP BY
  experiment_id,
  variant

HAVING COUNT(*) > 1