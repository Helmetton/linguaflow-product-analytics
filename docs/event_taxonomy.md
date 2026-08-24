# LinguaFlow Event Taxonomy

## Purpose

This document defines which product events exist, when they are emitted, and
which properties they carry. It is the source of truth for Sprint 2 event
generation and later funnel, activity, and retention analysis.

The `events` table has this grain:

> One row represents one recorded event produced by one user at one point in
> time.

## Naming rules

- Event names use lowercase `snake_case`.
- Names describe completed observations, not analytical conclusions.
- Event properties use stable keys and documented values.
- A new event or property must be documented before it is generated.
- Subscription lifecycle records will be generated in Sprint 3 and reconciled
  with their corresponding product events.

## Event definitions

| Event | Emitted when | Required properties | Main analytical use |
| --- | --- | --- | --- |
| `app_open` | The application enters the foreground | `open_source` | Sessions and return behaviour |
| `onboarding_started` | The onboarding flow is displayed | `flow_version` | Onboarding funnel denominator |
| `onboarding_step_completed` | A user completes one onboarding step | `step_number`, `step_name`, `flow_version` | Step-level funnel and drop-off |
| `onboarding_completed` | All required onboarding steps are complete | `flow_version` | Onboarding completion |
| `lesson_started` | A lesson begins | `lesson_id`, `difficulty`, `lesson_sequence` | Meaningful activity and engagement |
| `lesson_completed` | A started lesson is completed | `lesson_id`, `difficulty`, `lesson_sequence`, `duration_seconds` | Activation, activity, and learning engagement |
| `paywall_viewed` | A subscription paywall is displayed | `paywall_id`, `trigger` | Monetization funnel exposure |
| `app_crashed` | The application terminates unexpectedly | `crash_type`, `screen_name` | Reliability and guardrail analysis |

## Onboarding flow

The first version contains three ordered steps:

| Step | `step_name` | Meaning |
| ---: | --- | --- |
| 1 | `select_goal` | User selects a learning goal |
| 2 | `select_level` | User selects their current proficiency |
| 3 | `daily_reminder` | User chooses a reminder preference |

Valid sequence:

```text
app_open
  -> onboarding_started
  -> onboarding_step_completed (1)
  -> onboarding_step_completed (2)
  -> onboarding_step_completed (3)
  -> onboarding_completed
```

A user may leave the flow after any step. Steps cannot be skipped or completed
out of order in clean generated events.

## Lesson flow

A lesson must start before it can complete:

```text
lesson_started -> lesson_completed
```

A user can abandon a lesson, so `lesson_started` does not always have a matching
`lesson_completed`. `lesson_id` and `lesson_sequence` connect both events.

The project defines meaningful product activity as at least one
`lesson_started` or `lesson_completed` event. `app_open` alone is not sufficient.

## Sessions

`session_id` identifies one continuous period of product usage by one user.
Generated sessions follow these rules:

- every session begins with `app_open`;
- a session belongs to exactly one user and platform;
- generated gaps inside one session remain below 30 minutes;
- activity on a later day receives a new `session_id`.

A session may cross UTC midnight when an installation happens late in the day.

Later SQL work will reconstruct sessions from timestamps and compare the result
with the generated source `session_id`.

## Paywall exposure

The Sprint 2 generator may display `paywall_viewed` after a completed lesson.
The event records exposure only; it does not prove purchase intent or payment.
Trials, charges, renewals, cancellations, and refunds are added in Sprint 3.

For experiment `paywall_v2_q2_2026`, users whose first recorded paywall view
falls between 2026-04-01 and 2026-06-30 are assigned to control or treatment
one second before that exposure. Assignment records include every eligible
viewer, not only users who later start a trial.

## App versions and crashes

The event records the app version active at event time. Version `3.3.0` on
Android intentionally has a higher crash probability than other
platform-version combinations. This creates a hidden product issue that should
be discovered through analysis rather than stated in the final dashboard.

## Ingestion time and raw defects

`event_timestamp_utc` records when the event happened. `ingested_at_utc`
records when it arrived in the analytical source.

Most events arrive within 30 minutes. A small configured share arrives 24–72
hours later. The raw file also contains a small documented share of exact
duplicate events with repeated `event_id` values. These defects are intentional:
staging models must detect and handle them without editing the raw file.

## Valid user-journey rules

- No event occurs before installation.
- No onboarding event occurs before `onboarding_started`.
- `onboarding_completed` requires all three ordered steps.
- Lessons occur only after onboarding completion.
- `lesson_completed` requires a matching earlier `lesson_started`.
- `paywall_viewed` occurs only after at least one completed lesson.
- Every event user exists in `users`.
- Duplicate raw rows preserve the same `event_id` and payload.
