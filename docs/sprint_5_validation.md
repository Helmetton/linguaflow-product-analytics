# Sprint 5 Product Analytics Validation



## Technical summary



Sprint 5 created and validated the product-analytics layer in BigQuery.



The analysis confirms:



- average daily active users are 832;

- average DAU/MAU stickiness is 9.06%;

- onboarding completion among starters is 64.12%;

- activation within 24 hours is 40.19%;

- the largest onboarding loss occurs at the daily-reminder step;

- exact-day retention is 24.55% on D1, 12.28% on D7, and 2.95% on D30;

- TikTok has the weakest retention, while Apple Search Ads has the strongest;

- Android version 3.3.0 has a 7.16% session crash rate, approximately six times the normal rate;

- monthly-plan churn ranges from 33.83% to 44.14% in months with a valid starting subscriber base.



All data in this project is synthetic.



## Scope and metric definitions



An active user is a distinct user who starts or completes at least one lesson.

An `app\_open` event alone is not meaningful activity.



- DAU: distinct active users on a calendar date.

- WAU: distinct active users in the trailing seven-day window, including the current date.

- MAU: distinct active users in the trailing 30-day window, including the current date.

- Stickiness: DAU divided by MAU.

- Activation: a user completes onboarding and the first lesson within 24 hours of installation.

- Exact-day Dn retention: a user is active exactly `n` calendar days after installation.

- Monthly subscription churn: paid subscribers whose access expires during the month divided by paid subscribers active at the beginning of the month.



Users without a complete observation window are excluded from the applicable retention denominator.



## Analytical models



| Model | Grain | Purpose |

| --- | --- | --- |

| `fct\_user\_activity\_daily` | One row per active user and date | Meaningful daily activity |

| `mart\_engagement\_daily` | One row per calendar date | DAU, WAU, MAU, and stickiness |

| `fct\_user\_activation` | One row per installed user | Onboarding milestones and activation |

| `mart\_onboarding\_funnel` | One row per major funnel stage | Installation-to-activation funnel |

| `mart\_onboarding\_step\_funnel` | One row per onboarding step | Step-level onboarding loss |

| `fct\_user\_retention` | One row per installed user | D1, D7, and D30 eligibility and retention |

| `mart\_retention\_cohorts` | One row per cohort and segment combination | Weekly cohort retention |

| `mart\_crash\_rates` | One row per platform and event-time app version | Reliability guardrails |

| `fct\_subscription\_lifecycle` | One row per subscription | Subscription status and revenue |

| `mart\_subscription\_churn\_monthly` | One row per month and plan | Monthly churn |

| `mart\_product\_metrics\_by\_segment` | One row per segment type and value | Comparable activation and retention metrics |



## Engagement results



The daily activity fact contains:



- 170,965 unique user-day rows;

- 37,432 distinct active users;

- 217,991 lesson-start events;

- 187,510 lesson-completion events;

- zero duplicate user-day rows;

- zero rows without meaningful activity.



The engagement mart contains 211 continuous calendar dates from 2026-01-01

through 2026-07-30.



Metrics calculated after the first complete 30-day window are:



| Metric | Result |

| --- | ---: |

| Average DAU | 832.0 |

| Average WAU | 3,680.0 |

| Average MAU | 8,896.5 |

| Average stickiness | 9.06% |

| Minimum stickiness | 0.25% |

| Maximum stickiness | 15.27% |



Stickiness does not mean that the same users are active every day. It represents

the average share of the trailing monthly active audience that is active on a

particular day.



## Onboarding and activation



| Funnel stage | Users | Conversion from installation |

| --- | ---: | ---: |

| Installed | 60,000 | 100.00% |

| Onboarding started | 58,789 | 97.98% |

| Onboarding completed | 37,698 | 62.83% |

| First lesson completed | 37,203 | 62.00% |

| Activated within 24 hours | 24,116 | 40.19% |



Onboarding completion among users who started onboarding is 64.12%.



### Step-level onboarding loss



| Step reached | Users | Users lost from previous step | Drop-off |

| --- | ---: | ---: | ---: |

| Onboarding started | 58,789 | 0 | 0.00% |

| Goal selected | 53,561 | 5,228 | 8.89% |

| Level selected | 46,063 | 7,498 | 14.00% |

| Daily reminder selected | 37,698 | 8,365 | 18.16% |

| Onboarding completed | 37,698 | 0 | 0.00% |



The daily-reminder step is the largest onboarding bottleneck.



Completion rates across platform-version combinations range from 62.84% to

64.64%, so the overall onboarding loss is not strongly concentrated in one

platform or version.



Apple Search Ads has a slightly lower onboarding completion rate of 62.35%,

which is 1.77 percentage points below the overall rate. This difference is too

small to explain the full onboarding loss.



The event data identifies where users leave but cannot establish the

psychological reason for leaving. Possible explanations for the reminder-step

loss require additional interaction telemetry or user research.



## Exact-day retention



| Retention day | Retained users | Eligible users | Retention |

| --- | ---: | ---: | ---: |

| D1 | 14,732 | 60,000 | 24.55% |

| D7 | 7,365 | 60,000 | 12.28% |

| D30 | 1,771 | 60,000 | 2.95% |



All users are eligible for D30 because installations ended early enough to

provide a complete observation window before 2026-07-31.



### Retention by acquisition channel



| Channel | D1 | D7 | D30 |

| --- | ---: | ---: | ---: |

| TikTok | 18.24% | 8.42% | 2.24% |

| Meta | 24.60% | 12.37% | 2.74% |

| Organic | 25.71% | 12.66% | 3.08% |

| Google Ads | 25.72% | 13.43% | 3.25% |

| Apple Search Ads | 28.92% | 14.60% | 3.65% |



TikTok has the weakest retention at every measured interval. Apple Search Ads

has the strongest retention.



TikTok and Apple Search Ads each produce 214 D30-retained users, but Apple

Search Ads reaches that result from 5,868 installations compared with 9,537 for

TikTok. This indicates better retained-user efficiency, but profitability

cannot be evaluated without marketing spend and revenue.



The cohort-retention mart contains 1,350 unique cohort-segment rows and

reconciles exactly to the user-level retention totals.



## Reliability findings



Android version 3.3.0 has a clear reliability problem:



| Platform and version | Session crash rate | Crash-free users |

| --- | ---: | ---: |

| Android 3.3.0 | 7.16% | 84.38% |

| Other combinations | 1.15%-1.30% | Approximately 96%-97% |



Android 3.3.0 crashes approximately six times more frequently than the normal

session crash rate.



Android 3.3.0 also has the weakest Android D30 retention at 2.33%. This

descriptive association does not prove that crashes caused the lower retention.

Installation version, event-time version, and installation cohort are different

analytical dimensions and may confound the comparison.



## Subscription lifecycle and churn



The subscription lifecycle model reconciles to:



| Metric | Result |

| --- | ---: |

| Subscriptions | 3,465 |

| Paid subscriptions | 1,980 |

| Cancelled subscriptions | 1,044 |

| Expired subscriptions | 2,631 |

| Refunded subscriptions | 102 |

| Paid churned subscriptions | 1,146 |

| Charge events | 1,980 |

| Renewal events | 1,633 |

| Gross revenue | $55,993.87 |

| Refund value | $1,818.98 |

| Net revenue | $54,174.89 |



Gross revenue minus refunds equals net revenue with a zero reconciliation

difference.



Monthly-plan churn is:



| Month | Active at start | Churned | Churn rate |

| --- | ---: | ---: | ---: |

| February | 133 | 45 | 33.83% |

| March | 342 | 128 | 37.43% |

| April | 446 | 178 | 39.91% |

| May | 521 | 196 | 37.62% |

| June | 623 | 275 | 44.14% |

| July | 604 | 253 | 41.89% |



January churn is null because no paid subscribers existed at the beginning of

the first observation month.



Annual-plan churn is close to zero because annual subscriptions do not reach a

normal renewal boundary during the observation period. The small number of

annual expirations results from refunds.



Cancellation counts are reported separately because cancellation does not

remove access immediately. Churn is recognized when paid access expires.



## Validation checks



All analytical models passed the following checks:



- documented grain is preserved;

- user, user-day, subscription, date, cohort, and segment keys are unique;

- analytical counts reconcile to staging control totals;

- calculated rates are between zero and one;

- DAU is never greater than WAU, and WAU is never greater than MAU;

- censored users are not treated as non-retained;

- activation requires onboarding and first-lesson completion within 24 hours;

- cohort and segment totals reconcile to 60,000 users;

- gross revenue minus refunds equals net revenue;

- paid churn requires both a paid event and expiration;

- cancellation occurs before expiration.



## Limitations and interpretation



- The data is synthetic and deterministic.

- Descriptive differences do not establish causality.

- Exact-day retention differs from rolling or cumulative retention.

- App version at installation differs from app version recorded at event time.

- Early-crash comparisons are affected by activity and session selection.

- The current onboarding telemetry identifies the drop-off step but not user motivation.

- Marketing profitability requires spend, CAC, revenue, and ROAS analysis.

- January churn has no valid beginning-of-month denominator.



## Next steps



Sprint 6 will move the SQL transformations into dbt models, replace direct

table references with `source()` and `ref()`, add automated data tests, and

generate dbt documentation.

