# LinguaFlow Portfolio Walkthrough

## 30-second project summary

LinguaFlow is an end-to-end product analytics project for a fictional subscription language-learning app. I created deterministic synthetic data for 60,000 users, defined product and subscription metrics, built tested BigQuery/dbt transformations, analyzed engagement, onboarding, retention, reliability, and churn, evaluated a paywall A/B test in Python, and built a Power BI decision dashboard.

The main conclusion is that installation growth alone does not solve revenue growth. Weak retention is the broadest constraint, onboarding and one Android reliability issue add friction, acquisition quality varies by channel, and the new paywall treatment should be iterated rather than shipped.

## Interview structure

Use the following structure for a 5–7 minute walkthrough.

1. Business problem — 45 seconds
2. Data and architecture — 60 seconds
3. Metric and modeling decisions — 60 seconds
4. Main findings — 2 minutes
5. Experiment recommendation — 60 seconds
6. Limitations and next steps — 45 seconds

## 1. Business problem

LinguaFlow is a fictional freemium mobile app. Marketing spend and installations are increasing, but subscription revenue is not growing at the same rate.

The primary question is:

> What limits subscription-revenue growth: traffic quality, onboarding, the paywall, technical problems, or weak retention?

The analysis supports four stakeholder decisions:

- Product: which journey stage should be improved first;
- Growth: which acquisition segments require investigation;
- Engineering: which app version requires a reliability fix;
- Product Management: whether the new paywall should be shipped.

## 2. Data and architecture

I modeled six raw tables:

- users;
- events;
- subscriptions;
- campaigns;
- marketing spend;
- experiment assignments.

The data is synthetic and deterministic. A fixed random seed makes the datasets reproducible.

The pipeline is layered:

```text
Python generators
    → raw CSV files
    → BigQuery raw tables
    → dbt staging models
    → dbt facts and marts
    → Jupyter analysis and Power BI
```

Python tests validate generation logic. SQL reconciliation checks validate raw-to-staging transformations. dbt tests validate uniqueness, required values, relationships, accepted categories, and analytical grains.

## 3. Important analytical decisions

### Meaningful activity

An `app_open` does not count as product activity. A user must start or complete a lesson. This prevents passive opens from inflating DAU, WAU, MAU, and retention.

### Exact-day retention

D1, D7, and D30 measure activity exactly 1, 7, or 30 calendar days after installation. Users without a complete observation window are excluded from the relevant denominator.

### Revenue convention

Raw refund amounts remain positive. The negative effect is applied through the event type during transformation. This avoids mixing positive and negative conventions inside one raw amount column.

### Experiment population

The experiment uses intention-to-treat analysis with one row per assigned user and experiment. Non-converting users remain in the denominator, preserving randomization and preventing survivorship bias.

### Guardrails

The paywall is not judged only by trial starts. Paid conversion, revenue per user, D7 retention, crash-free users, cancellations, and refunds are also evaluated.

## 4. Main findings

### Engagement and activation

- Average DAU is 832.
- Average WAU is 3,680.
- Average MAU is 8,896.5.
- Average DAU/MAU stickiness is 9.06%.
- Onboarding completion among starters is 64.12%.
- Activation within 24 hours is 40.19%.
- The daily-reminder step is the largest onboarding loss.

The onboarding loss is meaningful, but it is not concentrated strongly enough in one acquisition segment to explain the complete revenue problem.

### Retention

- D1 exact-day retention is 24.55%.
- D7 exact-day retention is 12.28%.
- D30 exact-day retention is 2.95%.

Retention is the broadest product constraint because only a small share of installed users remain active after one month.

TikTok has the weakest retention at each measured interval. Apple Search Ads has the strongest. This indicates different user quality, but channel profitability still requires a complete spend, CAC, and revenue comparison.

### Reliability

Android version 3.3.0 has a 7.16% session crash rate, approximately six times the normal rate, and the weakest Android D30 retention at 2.33%.

This is a strong engineering-priority signal. The relationship is descriptive and does not prove that crashes caused lower retention.

### Subscriptions

- Gross subscription revenue is $55,993.87.
- Refunds are $1,818.98.
- Net subscription revenue is $54,174.89.
- Monthly-plan churn ranges from 33.83% to 44.14% in months with a valid beginning subscriber base.

High churn reinforces the retention problem after users enter the paid lifecycle.

## 5. Paywall experiment

The `paywall_v2_q2_2026` experiment contains 8,309 assigned users:

- control: 4,155;
- treatment: 4,154.

The assignment split is consistent with 50/50 randomization.

### Results

| Metric | Control | Treatment | Difference | Interpretation |
| --- | ---: | ---: | ---: | --- |
| Trial start within 7 days | 21.30% | 24.89% | +3.59 pp | Significant increase |
| Paid conversion within 30 days | 12.35% | 12.98% | +0.63 pp | Inconclusive |
| Net revenue per user within 30 days | $2.44 | $2.53 | +$0.09 | Inconclusive |
| Trial-to-paid conversion | 57.97% | 52.13% | -5.84 pp | Significant diagnostic decrease |

No statistically significant change was detected in D7 retention, crash-free users, cancellations, or refunds.

### Decision

```text
ITERATE — keep control as the default
```

The treatment successfully increases trial starts, but it does not provide reliable evidence of increased paid conversion or revenue. The lower trial-to-paid rate suggests that the treatment may attract lower-intent trial users or introduce downstream friction.

## 6. Answer to the primary business question

The evidence suggests that subscription-revenue growth is constrained by several connected problems rather than one isolated step:

1. **Weak retention is the broadest constraint.** D30 exact-day retention is only 2.95%.
2. **Onboarding and activation create early loss.** Only 40.19% of users activate within 24 hours.
3. **Acquisition quality varies.** TikTok retention is consistently weaker than Apple Search Ads retention.
4. **A specific technical issue requires action.** Android 3.3.0 has an abnormal crash rate.
5. **The tested paywall is not a complete solution.** It increases trials but not proven paid conversion or revenue.
6. **Paid-user churn remains high.** Monthly churn is above one third in valid months.

The recommended priority is to improve retention and Android reliability, investigate early user motivation and onboarding friction, and iterate on the paywall before scaling it.

## 7. Limitations

- All data is synthetic and cannot represent real customer behaviour.
- Exact-day retention differs from rolling or cumulative retention.
- Observational segment comparisons do not establish causality.
- The experiment has no predefined minimum detectable effect or guardrail non-inferiority margins.
- Segment-level experiment filtering is exploratory and not separately powered.
- Marketing profitability is not fully concluded without a unified spend-to-revenue mart.
- Longer-term subscription outcomes are outside the experiment observation window.

## 8. Next steps

1. Investigate why trial-to-paid conversion falls in the treatment.
2. Redesign the paywall and run a new randomized experiment.
3. Prioritize the Android 3.3.0 reliability fix and measure retention after release.
4. Improve telemetry around onboarding motivation and the daily-reminder step.
5. Build a unified channel-economics mart for spend, CAC, revenue, and ROAS.
6. Consider a churn model only after defining a decision use case and leakage-safe prediction point.

## Common interview questions

### Why did you use synthetic data?

It allowed me to build and share a complete reproducible pipeline without exposing personal or company data. I also embedded known patterns and quality problems so the validation and analysis had realistic objectives.

### Why use dbt after already writing SQL?

dbt turns separate SQL queries into a dependency-aware, tested, documented transformation project. `source()` and `ref()` make lineage explicit, and automated tests protect model grains and relationships.

### Why did you not ship the treatment when the primary metric improved?

Trial starts are an upstream driver, not the final commercial outcome. Paid conversion and revenue were inconclusive, and trial-to-paid conversion decreased. Shipping based only on the positive upstream metric would create metric-selection risk.

### What was the most important data-quality decision?

Preserving table grain and denominators. In particular, the experiment fact keeps every assigned user, and retention metrics exclude only users without a complete observation window.

### What would you change with real data?

I would define targets, minimum detectable effects, and non-inferiority margins before launch; validate tracking with production telemetry; add longer observation windows; and connect acquisition spend directly to subscription value.

### How was AI used?

AI assisted with code iteration, testing, troubleshooting, and documentation. I defined and reviewed the business rules, metric denominators, analytical interpretations, and final decisions, and I validated the outputs at each stage.
