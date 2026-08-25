# Sprint 4 BigQuery and Staging Validation



## Scope



Sprint 4 loaded the six synthetic LinguaFlow source tables into BigQuery,

validated their schemas and grains, created cleaned staging views, and

reconciled the raw and staging layers.



All data in this project is synthetic.



## BigQuery structure



The project uses three BigQuery datasets in the EU multi-region:



- `raw` for source data loaded without analytical transformations;

- `staging` for cleaned and standardized views;

- `analytics` for future business metrics and reporting models.



The project currently uses BigQuery Sandbox. Loaded resources may expire and

must remain reproducible from the repository.



## Raw tables



| Table | Grain | Raw rows |
| --- | --- | ---: |
| `users` | One row per installed user | 60,000 |
| `events` | One row per recorded event | 870,738 |
| `campaigns` | One row per campaign | 105 |
| `marketing_spend` | One row per campaign and date | 6,335 |
| `experiment_assignments` | One row per user and experiment | 8,309 |
| `subscriptions` | One row per subscription lifecycle event | 10,855 |



## Staging views



The following views were created:



- `staging.stg_users`

- `staging.stg_events`

- `staging.stg_campaigns`

- `staging.stg_marketing_spend`

- `staging.stg_experiment_assignments`

- `staging.stg_subscriptions`



Staging transformations standardize text values, preserve documented grains,

add useful derived fields, and retain raw source tables unchanged.



`stg_events` removes duplicate event IDs and adds ingestion-delay fields.

`stg_subscriptions` preserves positive raw refund amounts and adds

`signed_amount_usd` for net-revenue calculations.



## Raw-to-staging reconciliation



| Table | Raw rows | Staging rows | Removed rows | Status |
| --- | ---: | ---: | ---: | --- |
| `users` | 60,000 | 60,000 | 0 | PASS |
| `events` | 870,738 | 869,434 | 1,304 | PASS |
| `campaigns` | 105 | 105 | 0 | PASS |
| `marketing_spend` | 6,335 | 6,335 | 0 | PASS |
| `experiment_assignments` | 8,309 | 8,309 | 0 | PASS |
| `subscriptions` | 10,855 | 10,855 | 0 | PASS |



Only the 1,304 documented duplicate event rows were removed.



## Quality and business-rule checks



- All staging grains and primary or composite keys are valid.

- No orphan user or campaign relationships were found.

- Event timestamps, installation timestamps, and ingestion timestamps are

   logically ordered.

- The clean event view contains 6,871 unique delayed events.

- Marketing spend reports 44,389 paid installs, matching the number of paid

   acquired users.

- Experiment assignments are balanced: 4,155 control users and 4,154 treatment

   users.

- Every experiment assignment occurs one second before first paywall exposure.

- Subscription refund records reference valid earlier payments.

- Gross subscription revenue is $55,993.87.

- Refund value is $1,818.98.

- Net subscription revenue is $54,174.89.



## Reproducibility



Staging SQL is stored in `sql/staging`.



The complete raw-to-staging reconciliation query is stored in:



`sql/validation/raw_to_staging_reconciliation.sql`