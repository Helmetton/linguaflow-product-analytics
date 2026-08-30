# LinguaFlow Analytics Architecture

## Purpose

LinguaFlow is a synthetic product-analytics portfolio project that demonstrates the complete path from business requirements to tested data products and an evidence-based decision.

The architecture is designed for:

- deterministic data generation;
- explicit table grains and metric definitions;
- layered transformations;
- automated quality checks;
- reproducible product and experiment analysis;
- clear delivery to Product, Growth, and Engineering stakeholders.

All data is synthetic. The architecture is educational and is not presented as a production deployment.

## End-to-end data flow

```mermaid
flowchart LR
    A[Business requirements<br/>and metric definitions] --> B[Generator configuration<br/>fixed random seed]
    B --> C[Python generators]
    C --> D[Raw CSV datasets]

    D --> E[BigQuery raw dataset]
    E --> F[dbt staging models]
    F --> G[dbt analytics facts and marts]

    G --> H[Product and subscription analysis]
    G --> I[Experiment user outcomes]
    I --> J[Jupyter statistical analysis]
    I --> K[Power BI experiment dashboard]

    H --> L[Product, Growth, and Engineering findings]
    J --> M[Ship / iterate / stop decision]
    K --> M

    N[Python tests and validators] -. validate .-> C
    O[SQL reconciliation checks] -. validate .-> F
    P[dbt generic and singular tests] -. validate .-> G
    Q[Notebook and dashboard reconciliation] -. validate .-> J
    Q -. validate .-> K
```

## Architecture layers

| Layer | Main components | Responsibility |
| --- | --- | --- |
| Business definition | `docs/business_requirements.md`, `docs/metrics_dictionary.md`, `docs/data_contract.md` | Define decisions, metrics, grains, and quality rules before analysis |
| Configuration | `config/generator_config.yaml` | Store deterministic generation parameters and the random seed |
| Generation | `src/generate_*.py` | Create synthetic users, events, marketing, experiment, and subscription data |
| Raw storage | BigQuery `raw` dataset | Preserve source-shaped tables for loading and auditing |
| Staging | `models/staging` | Standardize types, clean values, remove event duplicates, and expose consistent columns |
| Analytics | `models/analytics` | Build reusable facts and marts for engagement, funnels, retention, reliability, subscriptions, and experiments |
| Statistical analysis | `notebooks/experiment_analysis.ipynb` | Validate randomization and calculate uplift, uncertainty, guardrails, and the experiment recommendation |
| Presentation | `dashboards/LinguaFlow_Experiment_Dashboard.pbix` | Provide an interactive decision view for Product and Growth stakeholders |
| Validation | `tests`, `dbt_tests`, `sql/validation`, sprint validation documents | Detect schema, grain, relationship, business-rule, and reconciliation problems |

## Raw data model

| Table | Grain | Primary identifier |
| --- | --- | --- |
| `users` | One row per installed user | `user_id` |
| `events` | One row per recorded event | `event_id` |
| `subscriptions` | One row per subscription lifecycle event | `subscription_event_id` |
| `campaigns` | One row per campaign | `campaign_id` |
| `marketing_spend` | One row per active campaign and date | `spend_id` |
| `experiment_assignments` | One row per user and experiment | `experiment_id + user_id` |

The raw layer intentionally contains realistic data-quality conditions. Cleaning logic is applied in staging so that the original source representation remains auditable.

## Staging layer

The six staging models create stable analytical inputs:

- `stg_users`;
- `stg_events`;
- `stg_subscriptions`;
- `stg_campaigns`;
- `stg_marketing_spend`;
- `stg_experiment_assignments`.

Staging responsibilities include:

- converting source strings to analytical data types;
- normalizing categorical values;
- preserving UTC timestamps;
- applying the signed-revenue convention;
- removing duplicate events where defined;
- retaining identifiers required for relationship tests.

## Analytics layer

The analytics layer is divided by business purpose.

### Engagement and activation

- `fct_user_activity_daily`;
- `fct_user_activation`;
- `mart_engagement_daily`;
- `mart_onboarding_funnel`;
- `mart_onboarding_step_funnel`.

### Retention and reliability

- `fct_user_retention`;
- `mart_retention_cohorts`;
- `mart_crash_rates`;
- `mart_product_metrics_by_segment`.

### Subscription economics

- `fct_subscription_lifecycle`;
- `mart_subscription_churn_monthly`.

### Experiment analysis

- `fct_experiment_user_outcomes` — one row per assigned user and experiment;
- `mart_experiment_results` — one row per experiment variant.

The user-level experiment fact preserves the intention-to-treat population. Users remain in the denominator even when they do not convert.

## Quality strategy

Quality checks are applied at several boundaries.

| Boundary | Checks |
| --- | --- |
| Generated data | Python unit tests, deterministic control totals, allowed values, date ranges, and journey rules |
| Raw to staging | Row-count reconciliation, duplicate handling, type conversion, null checks, and relationship checks |
| dbt analytics | `unique`, `not_null`, `relationships`, `accepted_values`, and custom grain tests |
| Experiment export | 8,309 rows, 8,309 distinct users, zero duplicate experiment-user rows, and no missing required values |
| Notebook to dashboard | Control and treatment counts, rates, revenue, guardrails, and chart order reconciled manually and programmatically |

## Reproducibility

- Synthetic data generation uses an explicit configuration and random seed.
- Generated raw CSV files are excluded from Git because they can be reproduced.
- dbt uses `source()` and `ref()` to make dependencies explicit.
- The notebook contains the complete statistical workflow and executes from top to bottom.
- The Power BI dashboard uses the validated user-level experiment export.
- Sprint validation documents record control totals, limitations, and execution results.

## Stakeholder outputs

| Stakeholder | Output | Decision supported |
| --- | --- | --- |
| Head of Product | Funnel, activation, retention, and experiment findings | Prioritize product improvements |
| Growth Manager | Channel and segment comparisons | Investigate acquisition quality and budget allocation |
| Product Manager | Notebook and Power BI experiment dashboard | Ship, iterate, or stop the new paywall |
| Engineering Lead | Crash-rate analysis by platform and app version | Prioritize reliability fixes |

## Current decision state

The architecture supports the validated experiment recommendation:

```text
ITERATE — keep control as the default
```

Treatment increased trial starts, but paid conversion and net revenue per assigned user remained inconclusive, while trial-to-paid conversion decreased.
