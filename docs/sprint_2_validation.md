# Sprint 2 Validation Baseline

## Purpose

This file records deterministic control totals for the Sprint 2 event generator.
The values below are produced from 60,000 synthetic users with `seed: 42` and
the configuration committed in `config/generator_config.yaml`.

These are reconciliation values, not business targets or real-company results.

## Dataset profile

| Check | Expected result |
| --- | ---: |
| Raw event rows | 870,738 |
| Distinct `event_id` values | 869,434 |
| Sessions | 205,181 |
| Users represented | 60,000 |
| Intentional duplicate rows | 1,304 |
| Intentional duplicate rate | 0.150% |
| Events delayed by at least 24 hours | 6,883 |
| Delayed-event rate | 0.790% |
| Event-date range | 2026-01-01 to 2026-07-30 |

`Rows participating in duplicate event IDs` is 2,608 because each duplicated
ID appears in both its original row and one repeated row. The actual number of
extra duplicate rows is 1,304.

## Event mix

| Event | Distinct events |
| --- | ---: |
| `app_open` | 205,181 |
| `onboarding_started` | 58,789 |
| `onboarding_step_completed` | 137,322 |
| `onboarding_completed` | 37,698 |
| `lesson_started` | 217,991 |
| `lesson_completed` | 187,510 |
| `paywall_viewed` | 21,332 |
| `app_crashed` | 3,611 |

## Product baselines

| Metric | Expected result |
| --- | ---: |
| Onboarding completion among starters | 64.12% |
| Activation among all acquired users | 40.19% |
| Exact-day D1 retention | 24.55% |
| Exact-day D7 retention | 12.28% |
| Exact-day D30 retention | 2.95% |

Activity and retention use `lesson_started` or `lesson_completed`, following
the canonical definition in `docs/metrics_dictionary.md`. A simple `app_open`
does not make a user active.

## Crash-rate control

| Platform and version | Session crash rate |
| --- | ---: |
| Android `3.3.0` | 7.16% |
| Other Android versions | approximately 1.20–1.30% |
| iOS versions | approximately 1.15–1.26% |

The elevated Android `3.3.0` crash rate is intentional. It creates a product
issue to discover later through segmented analysis.

## Validation rules passed

- all event users exist in `users`;
- no event occurs before installation;
- event dates agree with UTC event timestamps;
- ingestion timestamps do not precede event timestamps;
- event country and platform agree with `users`;
- each session belongs to one user and platform and begins with `app_open`;
- onboarding steps are ordered and complete without gaps;
- every completed lesson has a matching earlier lesson start;
- every paywall view follows a completed lesson in the session;
- intentional duplicate and delayed-event rates match the configuration.

