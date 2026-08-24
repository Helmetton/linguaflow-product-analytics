# Metrics Dictionary

This file is the source of truth for business metric definitions. Definitions may be refined before analytical marts are built.

## KPI hierarchy

Primary outcome metrics for the project are:

- paid conversion within 30 days of installation;
- 30-day net revenue per acquired user;
- D30 exact-day retention.

Driver metrics include onboarding completion, activation, paywall-to-trial,
trial-to-paid, D1/D7 retention and lessons completed per active user.

Guardrails include crash-free users, cancellation rate, refund rate and D7
retention for the paywall experiment.

Targets are intentionally deferred until a baseline has been generated and
validated.

## Active user

A user who starts or completes at least one lesson during the measurement period. A simple `app_open` is not sufficient.

## DAU / WAU / MAU

- DAU: distinct active users on a calendar date.
- WAU: distinct active users in the trailing 7-day window, including the current date.
- MAU: distinct active users in the trailing 30-day window, including the current date.

## Stickiness

Primary definition: `DAU / MAU`.

This measures the share of the monthly active audience that is active on an average day.

## Activation

A new user completes onboarding and completes the first lesson within 24 hours of installation.

## Exact-day retention

For an installation cohort, Dn retention is the share of users who are active exactly `n` calendar days after their installation date.

- D1: active one day after installation.
- D7: active seven days after installation.
- D30: active thirty days after installation.

## Cohort retention

Retention calculated separately for groups sharing an acquisition period or another attribute, such as channel, country, platform or experiment variant.

## Paid conversion within 30 days

Distinct acquired users whose first successful paid subscription charge occurs
within 30 days after installation, divided by distinct acquired users in the
eligible installation cohort.

Users who have not yet had a complete 30-day observation window are excluded
from final cohort comparisons.

## 30-day net revenue per acquired user

Successful subscription revenue generated during the first 30 days after
installation, minus refunds issued for those charges, divided by acquired users
with a complete 30-day observation window.

## Gross and net subscription revenue

- Gross subscription revenue: successful `charge` and `renewal` amounts.
- Refund value: positive `refund` amounts reported separately.
- Net subscription revenue: gross subscription revenue minus refund value.

Refund amounts are stored as positive values in the raw lifecycle table. Their
negative effect is applied from `event_type` during transformation so the raw
amount column never mixes positive and negative conventions.

## Crash-free users

Distinct users with at least one recorded session and no `app_crashed` event in
the measurement period, divided by distinct users with at least one recorded
session in that period.

## Subscription churn

Primary monthly definition:

`subscribers who expired or cancelled without renewal during the month / active subscribers at the beginning of the month`

Refund rate is reported separately and is not silently combined with churn.

## Marketing efficiency

- Click-through rate (CTR): `clicks / impressions`.
- Cost per click (CPC): `spend_usd / clicks`.
- Cost per install (CPI): `spend_usd / installs`.
- Customer acquisition cost (CAC): `spend_usd / new paying users`.

Ratios are calculated with safe division. When a denominator is zero, the
result is null rather than zero, negative, or infinite. Campaign-days with
spend but zero installs remain in the dataset because excluding them would
understate acquisition cost.
