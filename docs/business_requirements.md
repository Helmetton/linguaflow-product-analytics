# LinguaFlow Business Requirements

## 1. Product context

LinguaFlow is a fictional subscription-based mobile language-learning app. A
user installs the app, completes onboarding, takes lessons, encounters a
paywall, and may start a trial followed by a paid subscription.

All project data is synthetic, produced by a reproducible Python generator, and
does not describe a real company or real people.

## 2. Business problem

Marketing spend and installations are growing, but subscription revenue grows
more slowly. The team does not know where value is lost in the user journey:

- acquisition channels may bring low-quality users;
- users may fail to complete onboarding;
- users may not reach their first meaningful action;
- users may not return after installation;
- the paywall may increase trials but not paid subscriptions;
- crashes, cancellations, or refunds may reduce monetization.

## 3. Primary business question

> What limits subscription-revenue growth: traffic quality, onboarding, the
> paywall, technical problems, or weak retention?

## 4. Stakeholders

| Role | Decision supported |
| --- | --- |
| Head of Product | Which stages of the user journey should be improved first |
| Growth Manager | Which channels and campaigns should be scaled or reduced |
| Product Manager | Whether the new paywall should be rolled out to all users |
| Engineering Lead | Which app versions require technical fixes |

## 5. Decisions the project must support

1. Identify the largest loss between installation and paid subscription.
2. Compare user quality by channel, country, and platform.
3. Identify segments with weak D1, D7, and D30 retention.
4. Evaluate how crashes and app version affect activation and retention.
5. Make a `ship`, `iterate`, or `stop` decision for paywall variant B.
6. Reallocate marketing budget using CAC, LTV, and ROAS.

## 6. Analytical questions

### Acquisition

- How many installations does each channel generate?
- How do CPI, CAC, and ROAS differ?
- Which channels bring activated and paying users?

### Activation and engagement

- Where do users drop out of onboarding?
- How many users complete their first lesson within 24 hours?
- How do DAU, WAU, MAU, and stickiness change over time?

### Retention

- What are exact-day D1, D7, and D30 retention rates?
- Which cohorts, platforms, and channels retain users better?
- Is weak retention associated with crashes or a specific app version?

### Monetization

- What are the `paywall -> trial -> paid` conversion rates?
- How do ARPU, ARPPU, MRR, churn, and refund rate differ by segment?
- Does user acquisition pay back for each channel?

### Experiment

- Does paywall B increase trial starts within seven days?
- Does the effect persist for paid conversion and 30-day revenue per user?
- Does the treatment harm retention, cancellation, refund, or crash-free users?

## 7. KPI framework

### Primary outcome metrics

| Metric | Why it matters |
| --- | --- |
| Paid conversion within 30 days | Connects acquisition with the primary commercial outcome |
| 30-day net revenue per acquired user | Captures charges and refunds on a common time horizon |
| D30 retention | Shows whether users continue to receive value after one month |

### Driver metrics

- onboarding completion rate;
- activation rate;
- paywall-to-trial conversion;
- trial-to-paid conversion;
- D1 and D7 retention;
- lessons completed per active user.

### Guardrails

- crash-free users;
- cancellation rate;
- refund rate;
- D7 retention for the A/B test.

Targets are not assigned in advance. The project will first establish a
validated baseline from the synthetic data. Targets will then be treated as a
separate analytical decision instead of being fitted to generated results.

## 8. Analysis dimensions

- installation date and cohort;
- country;
- platform;
- app version;
- acquisition channel and campaign;
- selected language;
- experiment variant;
- subscription plan.

## 9. First-version scope

### In scope

- 60,000 users from January through June 2026;
- Android and iOS;
- five countries and five acquisition channels, including organic;
- onboarding, lessons, sessions, paywall, subscriptions, and crashes;
- marketing spend;
- one paywall A/B test;
- BigQuery, dbt, and Power BI;
- automated data-quality checks.

### Out of scope

- real personal data;
- uncapped lifetime-revenue prediction;
- cross-device advertising attribution;
- complex multi-touch attribution;
- time-varying prices or currencies;
- production deployment or real-time streaming.

## 10. Project completion criteria

The project is complete when:

1. every table has documented grain, keys, and quality rules;
2. raw data can be reproduced from a fixed-seed configuration;
3. staging models and marts build reproducibly in BigQuery/dbt;
4. tests detect the intentional raw-data defects;
5. primary totals reconcile across raw, staging, marts, and Power BI;
6. every KPI has a stable definition in the metrics dictionary;
7. the A/B test ends with an evidence-based decision;
8. final findings answer the primary business question;
9. the README allows another analyst to reproduce the project;
10. the author can explain every key decision without AI assistance.

## 11. Main assumptions

- one `user_id` represents one installation on one primary device;
- all timestamps are stored in UTC;
- acquisition channel is fixed at installation;
- organic acquisition has no `campaign_id`;
- meaningful activity is defined by lessons, not a simple app open;
- monetary values are stored in USD;
- subscription prices and renewal rules are fixed before the `subscriptions`
  table is generated.
