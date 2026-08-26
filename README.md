# LinguaFlow Product Analytics

An end-to-end product analytics portfolio project for a fictional language-learning mobile app with a freemium subscription model.

The project will simulate a realistic mobile analytics environment and answer one central business question:

> What limits subscription revenue growth: traffic quality, onboarding, the paywall, technical issues, or weak retention?

## Planned stack

- Python, pandas and NumPy for reproducible synthetic data generation
- BigQuery for storage and analytical SQL
- dbt for transformation models, tests and documentation
- Power BI for the product and subscription dashboard
- Python for A/B-test analysis and an optional churn model
- Git and GitHub for version control and portfolio presentation

## Planned datasets

| Table | Grain | Purpose |
| --- | --- | --- |
| `users` | One row per installed user | Acquisition and installation attributes |
| `events` | One row per event | Product behaviour and sessions |
| `subscriptions` | One row per subscription transaction/state change | Trials, payments, renewals, cancellations and refunds |
| `marketing_spend` | One row per active campaign and date | CAC, CPI and ROAS |
| `experiment_assignments` | One row per user in the experiment | Paywall A/B test |
| `campaigns` | One row per campaign | Campaign reference data |

## Current status

Sprints 1 through 5 are complete:

- [x] Define the business problem
- [x] Document stakeholders, decisions, scope and KPI hierarchy
- [x] Define the initial data contracts and table grains
- [x] Create a reproducible configuration
- [x] Implement the `users` generator
- [x] Add automated tests
- [x] Define the event taxonomy and valid user journeys
- [x] Generate and validate product events and sessions
- [x] Generate and validate campaigns and daily marketing spend
- [x] Generate and validate paywall experiment assignments
- [x] Generate and validate subscription lifecycle events
- [x] Load and validate raw tables in BigQuery
- [x] Build and reconcile the staging layer
- [x] Build analytical models
- [ ] Build a Power BI dashboard

## Quick start

Create and activate a Python virtual environment, then install the dependencies:

```bash
python -m venv .venv
python -m pip install -r requirements.txt
```

Generate the user table:

```bash
python -m src.generate_campaigns \
  --config config/generator_config.yaml \
  --output data/raw/campaigns.csv

python -m src.generate_users \
  --config config/generator_config.yaml \
  --output data/raw/users.csv

python -m src.generate_marketing_spend \
  --users data/raw/users.csv \
  --campaigns data/raw/campaigns.csv \
  --config config/generator_config.yaml \
  --output data/raw/marketing_spend.csv
```

Run the tests:

```bash
python -m pytest
```

Validate the generated CSV against the data contract:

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

Generate the event table:

```bash
python -m src.generate_events \
  --users data/raw/users.csv \
  --config config/generator_config.yaml \
  --output data/raw/events.csv

python -m src.generate_experiment_assignments \
  --events data/raw/events.csv \
  --users data/raw/users.csv \
  --config config/generator_config.yaml \
  --output data/raw/experiment_assignments.csv

python -m src.generate_subscriptions \
  --events data/raw/events.csv \
  --users data/raw/users.csv \
  --assignments data/raw/experiment_assignments.csv \
  --config config/generator_config.yaml \
  --output data/raw/subscriptions.csv
```

Validate the generated events:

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

The generated data is intentionally excluded from Git because it can be reproduced from the generator configuration and seed.

## Project documentation

- `docs/business_requirements.md` — business problem, stakeholders,
  decisions, scope and KPI framework
- `docs/data_contract.md` — table grains, columns and quality rules
- `docs/event_taxonomy.md` — event names, properties, and valid user journeys
- `docs/metrics_dictionary.md` — canonical metric definitions
- `docs/sprint_2_validation.md` — deterministic event control totals
- `docs/sprint_3_validation.md` — campaign, spend, experiment, and subscription
  control totals
- `PROJECT_PLAN.md` — implementation roadmap
- `docs/sprint_4_validation.md` — BigQuery loading, staging transformations,
  data-quality checks and raw-to-staging reconciliation
- `sql/staging` — reproducible BigQuery staging-view definitions
- `sql/validation` — reusable BigQuery data-quality and reconciliation queries
- `docs/sprint_5_validation.md` — product engagement, onboarding, retention,
  reliability, segmentation, and subscription-churn validation
- `sql/analytics` — reproducible BigQuery product-analytics models

## Data statement

All user and business data in this repository is synthetic. The dataset is designed to imitate a realistic mobile subscription product and must not be presented as real company data.
