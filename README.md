# LinguaFlow Product Analytics

An end-to-end product analytics portfolio project for a fictional language-learning mobile app with a freemium subscription model.

The project simulates a realistic mobile analytics environment and answers one central business question:

> What limits subscription revenue growth: traffic quality, onboarding, the paywall, technical issues, or weak retention?

## Portfolio overview

| Area | Portfolio evidence |
| --- | --- |
| Business framing | Stakeholders, decisions, KPI hierarchy, scope, and limitations |
| Data engineering | Six deterministic synthetic datasets and a documented data contract |
| Analytics engineering | BigQuery staging plus tested dbt facts and marts |
| Product analytics | Engagement, onboarding, activation, retention, reliability, churn, and segmentation |
| Experimentation | Intention-to-treat A/B analysis with confidence intervals, p-values, bootstrap revenue analysis, and guardrails |
| Visualization | Power BI decision dashboard for Product and Growth stakeholders |
| Reproducibility | Python tests, validators, SQL reconciliation, dbt tests, an executable notebook, and sprint validation records |

## Key business conclusion

The evidence suggests that weak retention is the broadest revenue-growth constraint: D30 exact-day retention is 2.95%, while monthly-plan churn exceeds one third in valid months. Onboarding creates additional early loss, acquisition quality varies by channel, and Android 3.3.0 has an abnormal crash rate. The tested paywall treatment increases trial starts but does not provide reliable evidence of improved paid conversion or revenue, so the recommendation is **ITERATE — keep control as the default**.

![LinguaFlow Power BI experiment dashboard](dashboards/linguaflow_experiment_dashboard.png)

## Quick portfolio navigation

- [Architecture and data flow](docs/architecture.md)
- [Interview walkthrough and case-study narrative](docs/portfolio_walkthrough.md)
- [Experiment validation and recommendation](docs/sprint_7_validation.md)
- [Experiment analysis notebook](notebooks/experiment_analysis.ipynb)
- [Power BI experiment dashboard](dashboards/LinguaFlow_Experiment_Dashboard.pbix)
- [Business requirements](docs/business_requirements.md)
- [Metric definitions](docs/metrics_dictionary.md)
- [Data contract](docs/data_contract.md)

## Technology stack

- Python, pandas, and NumPy for reproducible synthetic data generation
- BigQuery for data storage and analytical SQL
- dbt for transformation models, tests, and documentation
- Power BI for the product and subscription dashboard
- Python for A/B-test analysis and an optional churn model
- Git and GitHub for version control and portfolio presentation

## Datasets

| Table | Grain | Purpose |
| --- | --- | --- |
| `users` | One row per installed user | Acquisition and installation attributes |
| `events` | One row per recorded event | Product behaviour and sessions |
| `subscriptions` | One row per subscription lifecycle event | Trials, payments, renewals, cancellations, expirations, and refunds |
| `campaigns` | One row per campaign | Campaign reference data |
| `marketing_spend` | One row per active campaign and date | Marketing cost, CPI, CAC, and ROAS inputs |
| `experiment_assignments` | One row per user and experiment | Paywall A/B-test assignment |

## Current status

The core Sprints 1 through 8 are complete:

- [x] Define the business problem
- [x] Document stakeholders, decisions, scope, and KPI hierarchy
- [x] Define the initial data contracts and table grains
- [x] Create a reproducible generator configuration
- [x] Implement the synthetic-data generators
- [x] Add automated Python tests
- [x] Define the event taxonomy and valid user journeys
- [x] Generate and validate product events and sessions
- [x] Generate and validate campaigns and daily marketing spend
- [x] Generate and validate paywall experiment assignments
- [x] Generate and validate subscription lifecycle events
- [x] Load and validate raw tables in BigQuery
- [x] Build and reconcile the staging layer
- [x] Build analytical models
- [x] Migrate transformations into dbt models
- [x] Replace direct dependencies with `source()` and `ref()`
- [x] Add and pass 114 automated dbt data tests
- [x] Generate dbt documentation and the dependency graph
- [x] Analyze the paywall A/B test
- [x] Build and validate a Power BI experiment dashboard
- [x] Finalize the portfolio presentation and interview walkthrough

The optional churn-model extension is intentionally deferred until a specific prediction decision, target population, and leakage-safe prediction timestamp are defined.

## Quick start

Create a Python virtual environment and install the dependencies:

```bash
python -m venv .venv
python -m pip install -r requirements.txt
```

Generate campaigns and users:

```bash
python -m src.generate_campaigns \
  --config config/generator_config.yaml \
  --output data/raw/campaigns.csv

python -m src.generate_users \
  --config config/generator_config.yaml \
  --output data/raw/users.csv
```

Generate marketing spend:

```bash
python -m src.generate_marketing_spend \
  --users data/raw/users.csv \
  --campaigns data/raw/campaigns.csv \
  --config config/generator_config.yaml \
  --output data/raw/marketing_spend.csv
```

Generate product events:

```bash
python -m src.generate_events \
  --users data/raw/users.csv \
  --config config/generator_config.yaml \
  --output data/raw/events.csv
```

Generate experiment assignments:

```bash
python -m src.generate_experiment_assignments \
  --events data/raw/events.csv \
  --users data/raw/users.csv \
  --config config/generator_config.yaml \
  --output data/raw/experiment_assignments.csv
```

Generate subscription lifecycle events:

```bash
python -m src.generate_subscriptions \
  --events data/raw/events.csv \
  --users data/raw/users.csv \
  --assignments data/raw/experiment_assignments.csv \
  --config config/generator_config.yaml \
  --output data/raw/subscriptions.csv
```

Run the Python tests:

```bash
python -m pytest
```

Validate campaigns, users, and marketing spend:

```bash
python -m src.validate_campaigns \
  --campaigns data/raw/campaigns.csv \
  --users data/raw/users.csv \
  --config config/generator_config.yaml

python -m src.validate_users \
  --users data/raw/users.csv \
  --config config/generator_config.yaml

python -m src.validate_marketing_spend \
  --marketing-spend data/raw/marketing_spend.csv \
  --campaigns data/raw/campaigns.csv \
  --users data/raw/users.csv \
  --config config/generator_config.yaml
```

Validate events, experiment assignments, and subscriptions:

```bash
python -m src.validate_events \
  --events data/raw/events.csv \
  --users data/raw/users.csv \
  --config config/generator_config.yaml

python -m src.validate_experiment_assignments \
  --assignments data/raw/experiment_assignments.csv \
  --events data/raw/events.csv \
  --users data/raw/users.csv \
  --config config/generator_config.yaml

python -m src.validate_subscriptions \
  --subscriptions data/raw/subscriptions.csv \
  --events data/raw/events.csv \
  --users data/raw/users.csv \
  --assignments data/raw/experiment_assignments.csv \
  --config config/generator_config.yaml
```

The generated CSV files are intentionally excluded from Git because they can be reproduced from the generator configuration and deterministic seed.

## dbt workflow

The dbt project transforms the BigQuery raw sources into staging and analytics views.

On this Windows environment, local dbt execution is blocked by Application Control. The validated build was therefore run in Google Cloud Shell without disabling or weakening the Windows security policy.

Create a Cloud Shell Python environment and install the project dependencies:

```bash
python3 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
```

Copy the example profile to dbt's standard configuration location:

```bash
mkdir -p ~/.dbt
cp config/dbt_profiles.example.yml ~/.dbt/profiles.yml
```

Validate the project configuration and BigQuery connection:

```bash
./.venv/bin/dbt debug
```

Build all dbt models and run all data tests:

```bash
./.venv/bin/dbt build
```

Generate the dbt catalog and dependency documentation:

```bash
./.venv/bin/dbt docs generate
```

The validated dbt build created 17 views and passed 114 data tests with zero warnings, errors, or skipped operations.

## Experiment-analysis workflow

The Sprint 7 analysis uses one row per assigned user and experiment. It follows an intention-to-treat approach, validates the assignment split, compares binary outcomes with confidence intervals and p-values, and evaluates revenue per assigned user with bootstrap resampling.

The reproducible notebook is stored at:

```text
notebooks/experiment_analysis.ipynb
```

The Power BI dashboard is stored at:

```text
dashboards/LinguaFlow_Experiment_Dashboard.pbix
```

The dashboard compares control and treatment for trial starts, paid conversion, revenue per user, the trial-to-paid diagnostic, and four guardrails. It also supports exploratory filtering by platform, country, and acquisition channel.

## dbt project structure

| Path | Purpose |
| --- | --- |
| `dbt_project.yml` | Main dbt project configuration |
| `config/dbt_profiles.example.yml` | Safe BigQuery connection profile example |
| `models/staging` | Six staging models and their tests |
| `models/analytics` | Eleven product-analytics models and their tests |
| `models/staging/_sources.yml` | Definitions of the six raw BigQuery sources |
| `macros/generate_schema_name.sql` | Exact BigQuery dataset naming |
| `dbt_tests/no_duplicate_experiment_assignments.sql` | Custom assignment-grain test |

## Validated dbt results

The command `dbt debug` confirmed that:

- `profiles.yml` is valid;
- `dbt_project.yml` is valid;
- the BigQuery adapter is available;
- OAuth authentication works;
- the `linguaflow-analytics` project is accessible;
- the BigQuery location is `EU`;
- the connection test passes.

The command `dbt build` produced:

| Result | Count |
| --- | ---: |
| Staging and analytics views | 17 |
| Data tests passed | 114 |
| Total successful operations | 131 |
| Warnings | 0 |
| Errors | 0 |
| Skipped operations | 0 |

The command `dbt docs generate` documented:

- 17 models;
- 6 sources;
- 114 data tests;
- 562 macros.

Generated dbt artifacts are written to `target/`. This directory is excluded from Git because the documentation can be reproduced from the project files.

## Key validated product findings

The synthetic data currently produces the following validated results:

- 60,000 installed users;
- average DAU of 832;
- average WAU of 3,680;
- average MAU of 8,896.5;
- average DAU/MAU stickiness of 9.06%;
- onboarding completion among starters of 64.12%;
- activation within 24 hours of 40.19%;
- D1 exact-day retention of 24.55%;
- D7 exact-day retention of 12.28%;
- D30 exact-day retention of 2.95%;
- Android version 3.3.0 session crash rate of 7.16%;
- gross subscription revenue of $55,993.87;
- refunds of $1,818.98;
- net subscription revenue of $54,174.89.

These results are descriptive and do not establish causality.

## Validated experiment findings

The synthetic `paywall_v2_q2_2026` experiment contains 8,309 assigned users: 4,155 control users and 4,154 treatment users.

- 7-day trial starts increased from 21.30% to 24.89% (+3.59 percentage points, p = 0.000103);
- 30-day paid conversion increased from 12.35% to 12.98%, but the result was inconclusive (p = 0.3887);
- 30-day net revenue per assigned user increased from $2.44 to $2.53, but the result was inconclusive (p = 0.6833);
- trial-to-paid conversion decreased from 57.97% to 52.13% (p = 0.0104);
- no statistically significant change was detected in D7 retention, crash-free rate, cancellation rate, or refund rate.

The evidence-based recommendation is **ITERATE — keep control as the default**. The treatment improved trial starts but did not provide reliable evidence of improved paid conversion or revenue.

## Project documentation

- `PROJECT_PLAN.md` — implementation roadmap
- `docs/business_requirements.md` — business problem, stakeholders, decisions, scope, and KPI framework
- `docs/data_contract.md` — table grains, columns, and data-quality rules
- `docs/event_taxonomy.md` — event names, properties, and valid user journeys
- `docs/metrics_dictionary.md` — canonical metric definitions
- `docs/sprint_2_validation.md` — deterministic event control totals
- `docs/sprint_3_validation.md` — campaign, spend, experiment, and subscription control totals
- `docs/sprint_4_validation.md` — BigQuery loading, staging transformations, data-quality checks, and reconciliation
- `docs/sprint_5_validation.md` — engagement, onboarding, retention, reliability, segmentation, and subscription-churn validation
- `docs/sprint_6_validation.md` — dbt migration, connection, build, testing, and documentation validation
- `docs/sprint_7_validation.md` — experiment design, statistical results, guardrails, dashboard validation, and rollout recommendation
- `docs/sprint_8_validation.md` — portfolio architecture, narrative, navigation, and final validation
- `docs/architecture.md` — end-to-end system design, model layers, grains, quality controls, and stakeholder outputs
- `docs/portfolio_walkthrough.md` — interview-ready business narrative, findings, decisions, limitations, and common questions
- `notebooks/experiment_analysis.ipynb` — reproducible experiment analysis and statistical tests
- `dashboards/LinguaFlow_Experiment_Dashboard.pbix` — Power BI experiment decision dashboard
- `sql/staging` — reproducible BigQuery staging-view definitions
- `sql/analytics` — reproducible BigQuery product-analytics models
- `sql/validation` — reusable BigQuery data-quality and reconciliation queries

## Data statement

All user and business data in this repository is synthetic and deterministic. The dataset is designed to imitate a realistic mobile subscription product and must not be presented as real company data.
