# Sprint 3 Validation

## Purpose

This document records deterministic control totals and data-quality checks for
the synthetic Sprint 3 campaign, marketing-spend, experiment-assignment, and
subscription datasets. All results use random seed `42` and the configuration
in `config/generator_config.yaml`.

These values describe fictional LinguaFlow data and must not be presented as
real company performance.

## Control totals

| Dataset or measure | Validated result |
| --- | ---: |
| Paid campaigns | 105 |
| Paid users linked to campaigns | 44,389 |
| Daily marketing-spend rows | 6,335 |
| Zero-install campaign-days retained | 35 |
| Total synthetic marketing spend | $117,075.35 |
| Eligible experiment assignments | 8,309 |
| Control assignments | 4,155 |
| Treatment assignments | 4,154 |
| Subscription lifecycle rows | 10,855 |
| Distinct subscriptions/trials | 3,465 |
| First successful charges | 1,980 |
| Monthly renewals | 1,633 |
| Refunds | 102 |
| Gross subscription revenue | $55,993.87 |
| Refund value | $1,818.98 |
| Net subscription revenue | $54,174.89 |

Marketing installs reconcile exactly to the 44,389 paid users. Net revenue
reconciles as gross subscription revenue minus positive raw refund amounts.

## Experiment funnel reconciliation

| Variant | Assigned | Trials | Paid | Trial rate | Trial-to-paid | Paywall-to-paid |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Control | 4,155 | 885 | 513 | 21.30% | 57.97% | 12.35% |
| Treatment | 4,154 | 1,034 | 539 | 24.89% | 52.13% | 12.98% |

Treatment produces more trial starts, but its lower trial-to-paid conversion
leaves final paywall-to-paid conversion only 0.63 percentage points above
control. This is an intentionally ambiguous synthetic result. A rollout
decision is deferred until Sprint 7, when confidence intervals and guardrail
metrics will be evaluated.

## Quality checks performed

### Campaigns and marketing spend

- Campaign IDs are unique and exclude organic acquisition.
- Every paid user references an active campaign with matching channel, country,
  and platform.
- The natural marketing-spend key (`spend_date`, `campaign_id`) is unique.
- All 6,335 expected active campaign-days are present.
- Daily attributed installs reconcile exactly to users grouped by
  (`campaign_id`, `install_date`).
- Zero-install days retain positive spend so later CPI calculations do not
  understate acquisition cost.

### Experiment assignments

- (`experiment_id`, `user_id`) is unique.
- Every user whose first recorded paywall exposure occurs during the experiment
  is assigned exactly once.
- Assignment occurs one second before exposure and after installation.
- Control and treatment are balanced overall and within platform, country, and
  acquisition-channel randomization strata.

### Subscription lifecycles

- Subscription event IDs are unique and every user exists in `users`.
- Lifecycle order follows valid state transitions from trial to payment,
  renewal, cancellation, refund, and expiry.
- Monthly charges and renewals equal $9.99; annual charges equal $59.99.
- Refunds are positive, match the original payment amount, and reference an
  existing charge or renewal.
- Cancellation occurs before access expiry rather than removing access
  immediately.
- Annual renewals and all other events after 2026-07-31 are excluded through
  right censoring.

## Reproduction commands

Run the full automated test suite:

```bash
python -m pytest
```

The validated result is:

```text
42 passed
```

Run the Sprint 3 validators after generating all raw files:

```bash
python -m src.validate_campaigns \
  --campaigns data/raw/campaigns.csv \
  --users data/raw/users.csv \
  --config config/generator_config.yaml

python -m src.validate_marketing_spend \
  --marketing-spend data/raw/marketing_spend.csv \
  --campaigns data/raw/campaigns.csv \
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

## Known and intentional conditions

- All data is synthetic and reproducible rather than observed company data.
- Realized conversion rates vary around configured probabilities because user
  outcomes are randomized.
- Raw product events include documented intentional duplicate event IDs.
  Experiment eligibility deduplicates those records before selecting each
  user's first paywall exposure.
- Recent trials and active paid periods may not have a final outcome before the
  observation boundary. They remain right-censored rather than being assigned
  an invented future event.

Sprint 3 data is structurally consistent and ready for the BigQuery loading and
staging work in Sprint 4.
