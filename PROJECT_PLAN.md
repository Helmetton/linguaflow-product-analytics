# LinguaFlow Project Plan

## Goal

Build a Product Data Analyst portfolio project that demonstrates the complete
analytical workflow, not only a dashboard:

1. define the business problem;
2. design the data model;
3. generate reproducible raw data;
4. load and transform data in BigQuery;
5. validate data quality;
6. perform product and subscription analysis;
7. evaluate an A/B test;
8. build a Power BI dashboard;
9. document the work through Git history.

## Primary business question

Why does installation growth not produce comparable subscription-revenue
growth?

The stakeholders, decisions, KPI framework, assumptions, and project scope are
documented in `docs/business_requirements.md`.

Potential causes to investigate:

- low-quality users from specific acquisition channels;
- user drop-off during onboarding;
- weak retention;
- technical problems in one Android app version;
- an ambiguous outcome from the new paywall;
- high cancellation or refund rates.

## Delivery stages

### Sprint 1: Foundation and users

- create the project structure;
- define the data contracts;
- create a reproducible generator configuration;
- generate 60,000 users;
- validate uniqueness, date ranges, and allowed categories.

Done when `users.csv` is reproduced with one command and all tests pass.

### Sprint 2: Events and sessions

- define the event taxonomy;
- generate onboarding, lesson, paywall, and subscription-related events;
- create session identifiers;
- introduce app versions and crashes;
- add a controlled number of realistic raw-data defects.

Done when every clean user journey is logically possible and control
distributions agree with the configuration.

### Sprint 3: Subscriptions, marketing, and experiment

- create trials, purchases, renewals, cancellations, and refunds;
- generate marketing spend;
- randomize eligible users into the A/B test;
- finalize primary, secondary, and guardrail metrics.

### Sprint 4: BigQuery and data quality

- load raw tables;
- verify schema and grain;
- detect duplicates, missing values, and broken relationships;
- create the staging layer;
- perform reconciliation.

### Sprint 5: Product analytics

- calculate DAU, WAU, MAU, and stickiness;
- analyze the onboarding funnel and activation;
- calculate D1, D7, and D30 retention;
- build cohort-retention analysis;
- calculate subscription churn;
- segment results by platform, country, version, and channel.

### Sprint 6: dbt

- move SQL transformations into dbt models;
- use `source()` and `ref()`;
- add `unique`, `not_null`, `relationships`, and `accepted_values` tests;
- generate dbt documentation.

### Sprint 7: A/B test and Power BI

- validate randomization;
- calculate uplift and confidence intervals;
- evaluate guardrails;
- make an evidence-based rollout decision;
- build a dashboard for the Product and Growth teams.

### Sprint 8: Portfolio and optional ML

- finalize the README and architecture documentation;
- document findings, limitations, and recommendations;
- optionally build a churn model without target leakage;
- prepare a project walkthrough for interviews.

## AI-assisted workflow

Codex supports code, tests, and documentation. The project owner defines the
metrics, validates results, and must be able to explain every key decision.
