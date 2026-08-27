# Sprint 6 dbt Validation



## Technical summary



Sprint 6 migrated the LinguaFlow BigQuery transformations into a tested and documented dbt project.



The dbt project now contains:



- 6 raw BigQuery sources;

- 6 staging models;

- 11 analytics models;

- 114 automated data tests;

- 1 custom singular test;

- generated dbt documentation and a dependency graph.



All data in this project is synthetic.



## Project structure



The main dbt files are:



- `dbt_project.yml` — dbt project configuration;

- `config/dbt_profiles.example.yml` — safe BigQuery connection example;

- `models/staging/_sources.yml` — raw BigQuery source definitions;

- `models/staging/_staging_models.yml` — staging model documentation and tests;

- `models/analytics/_analytics_models.yml` — analytics model documentation and tests;

- `macros/generate_schema_name.sql` — exact BigQuery dataset naming;

- `dbt_tests/no_duplicate_experiment_assignments.sql` — custom grain test.



## Sources and dependencies



The following raw BigQuery tables are declared with `source()`:



- `users`;

- `events`;

- `subscriptions`;

- `campaigns`;

- `marketing_spend`;

- `experiment_assignments`.



All transformed dependencies use `ref()`.



This allows dbt to determine the correct model execution order and create a dependency graph.



## Staging models



The staging layer contains:



- `stg_users`;

- `stg_events`;

- `stg_subscriptions`;

- `stg_campaigns`;

- `stg_marketing_spend`;

- `stg_experiment_assignments`.



These models clean raw values, convert columns to their correct data types, remove duplicate events where required, and create analysis-ready fields.



## Analytics models



The analytics layer contains:



- `fct_user_activity_daily`;

- `fct_user_activation`;

- `fct_user_retention`;

- `fct_subscription_lifecycle`;

- `mart_engagement_daily`;

- `mart_onboarding_funnel`;

- `mart_onboarding_step_funnel`;

- `mart_crash_rates`;

- `mart_retention_cohorts`;

- `mart_subscription_churn_monthly`;

- `mart_product_metrics_by_segment`.



## Automated tests



The dbt project uses the following generic tests:



- `unique` — verifies that primary keys contain no duplicates;

- `not_null` — verifies that required fields are populated;

- `relationships` — verifies that foreign keys reference existing parent records;

- `accepted_values` — verifies that categorical fields contain only allowed values.



A custom singular test verifies that each user has no more than one assignment per experiment.



## Execution environment



Local dbt execution was blocked by Windows Application Control.



The project was therefore executed in Google Cloud Shell using:



- Python virtual environment;

- `dbt-core 1.12.3`;

- `dbt-bigquery 1.12.0`;

- OAuth authentication;

- BigQuery project `linguaflow-analytics`;

- BigQuery location `EU`;

- 4 execution threads.



The Windows security policy was not disabled or weakened.



## Connection validation



The command:



```bash

./.venv/bin/dbt debug

```

confirmed:

- `profiles.yml` was found and valid;
- `dbt_project.yml` was found and valid;
- the BigQuery adapter was registered;
- the target project and location were correct;
- the BigQuery connection succeeded;
- all configuration checks passed.

## Build validation

The command:

```bash
./.venv/bin/dbt build
```

completed successfully.

Results:

| Check | Result |
| --- | ---: |
| Staging and analytics views built | 17 |
| Data tests passed | 114 |
| Total successful operations | 131 |
| Warnings | 0 |
| Errors | 0 |
| Skipped operations | 0 |
| Runtime | 46.95 seconds |

Final dbt result:

```text
PASS=131 WARN=0 ERROR=0 SKIP=0 TOTAL=131
```

## Documentation validation

The command:

```bash
./.venv/bin/dbt docs generate
```

successfully generated documentation for:

- 17 models;
- 6 sources;
- 114 data tests;
- 562 macros.

The catalog was written to:

```text
target/catalog.json
```

The generated `target` directory is excluded from Git because it can be reproduced from the project files.

The `table_owner` runtime messages produced during catalog generation are non-blocking library warnings and did not prevent successful documentation generation.

## Conclusion

Sprint 6 is technically validated.

The project now has:

- reproducible SQL transformations;
- explicit source and model dependencies;
- automated data-quality tests;
- validated BigQuery connectivity;
- generated technical documentation;
- a dependency graph suitable for explaining the data pipeline.

## Next steps

Sprint 7 will:

- validate A/B-test randomization;
- calculate conversion uplift and confidence intervals;
- evaluate experiment guardrails;
- make a rollout recommendation;
- prepare Power BI dashboard tables and visualizations.

