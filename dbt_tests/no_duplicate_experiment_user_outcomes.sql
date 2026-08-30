SELECT
  experiment_id,
  user_id,
  COUNT(*) AS outcome_row_count

FROM {{ ref('fct_experiment_user_outcomes') }}

GROUP BY
  experiment_id,
  user_id

HAVING COUNT(*) > 1