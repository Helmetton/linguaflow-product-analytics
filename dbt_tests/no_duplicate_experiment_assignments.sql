SELECT
  experiment_id,
  user_id,
  COUNT(*) AS assignment_count

FROM {{ ref('stg_experiment_assignments') }}

GROUP BY
  experiment_id,
  user_id

HAVING COUNT(*) > 1