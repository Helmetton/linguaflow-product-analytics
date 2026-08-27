SELECT
  TRIM(experiment_id) AS experiment_id,
  user_id,
  LOWER(TRIM(variant)) AS variant,
  assigned_at_utc,
  DATE(assigned_at_utc) AS assigned_date,
  LOWER(TRIM(eligibility_reason)) AS eligibility_reason,
  LOWER(TRIM(variant)) = 'treatment'
    AS is_treatment

FROM {{ source('raw', 'experiment_assignments') }}