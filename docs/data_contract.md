# LinguaFlow Data Contract

## General rules

- All timestamps are stored in UTC.
- Synthetic users contain no real personal information.
- Every table has an explicitly documented grain.
- Raw data is never edited manually after generation.
- Transformations must be reproducible in SQL/dbt.
- Currency values will be stored in USD.

## `users`

**Grain:** one row per app installation/user.

| Column | Type | Null allowed | Description |
| --- | --- | --- | --- |
| `user_id` | STRING | No | Synthetic unique user identifier |
| `install_timestamp_utc` | TIMESTAMP | No | Installation timestamp in UTC |
| `install_date` | DATE | No | UTC calendar date of installation |
| `country` | STRING | No | ISO-like country code used in the project |
| `platform` | STRING | No | `android` or `ios` |
| `device_model` | STRING | No | Synthetic device family/model |
| `os_version` | STRING | No | Synthetic operating-system version |
| `app_version` | STRING | No | Version installed at acquisition |
| `acquisition_channel` | STRING | No | Paid channel or `organic` |
| `campaign_id` | STRING | Yes | Null only for organic acquisition |
| `language_selected` | STRING | No | Learning language selected during signup |

### Quality rules

- `user_id` is unique and not null.
- `install_date` equals the UTC date of `install_timestamp_utc`.
- Apple Search Ads is available only on iOS.
- Organic users have no campaign ID.
- Paid users have a campaign ID.
- Installation timestamps fall between 2026-01-01 and 2026-06-30 inclusive.

## `events`

**Grain:** one row per recorded user event.

| Column | Type | Null allowed | Description |
| --- | --- | --- | --- |
| `event_id` | STRING | No | Unique synthetic event identifier |
| `event_timestamp_utc` | TIMESTAMP | No | Time when the event occurred |
| `event_date` | DATE | No | UTC date derived from event time |
| `ingested_at_utc` | TIMESTAMP | No | Time when the event reached the analytical source |
| `user_id` | STRING | No | User who produced the event |
| `session_id` | STRING | No | Synthetic session identifier |
| `event_name` | STRING | No | Controlled event name from the event taxonomy |
| `platform` | STRING | No | Platform recorded with the event |
| `country` | STRING | No | Country recorded with the event |
| `app_version` | STRING | No | App version active at event time |
| `event_properties` | JSON | Yes | Event-specific attributes |

### Quality rules

- `event_id` is unique and not null.
- Every `user_id` exists in `users`.
- `event_timestamp_utc` is not earlier than the user's installation timestamp.
- `event_date` equals the UTC date of `event_timestamp_utc`.
- `ingested_at_utc` is not earlier than `event_timestamp_utc`.
- `platform` and `country` agree with `users` in the first project version.
- Every session belongs to one user and one platform.
- Intentional raw duplicates and delayed events are documented in the
  generation manifest and removed or handled in staging.

The complete event taxonomy and event-specific JSON properties are documented
in `docs/event_taxonomy.md`.

## `subscriptions`

**Grain:** one row per subscription lifecycle event.

| Column | Type | Null allowed | Description |
| --- | --- | --- | --- |
| `subscription_event_id` | STRING | No | Unique lifecycle-event identifier |
| `subscription_id` | STRING | No | Identifier shared by events from one subscription |
| `user_id` | STRING | No | Subscription owner |
| `event_timestamp_utc` | TIMESTAMP | No | Lifecycle-event time |
| `event_type` | STRING | No | `trial_started`, `charge`, `renewal`, `cancelled`, `expired` or `refund` |
| `plan_type` | STRING | No | `monthly` or `annual` |
| `amount_usd` | NUMERIC | Yes | Gross amount for charge, renewal or refund records |
| `currency` | STRING | No | `USD` in the first version |
| `related_charge_id` | STRING | Yes | Original charge referenced by a refund |
| `payment_status` | STRING | Yes | Payment result when applicable |

### Quality rules

- `subscription_event_id` is unique and not null.
- Every `user_id` exists in `users`.
- Subscription events do not occur before installation.
- A paid charge cannot precede its trial when the subscription has a trial.
- A refund references an existing successful charge.
- Non-financial events have null `amount_usd`.
- Financial amounts are positive; the sign is applied during net-revenue
  calculation according to `event_type`.
- Monthly charges and renewals are `9.99` USD; annual charges are `59.99` USD.
- A trial lasts seven days, and renewals are generated only for monthly plans
  within the observation window ending 2026-07-31.
- Cancellation records occur before access expires; cancellation does not
  remove access immediately.
- Refund amounts remain positive and reference the successful `charge` or
  `renewal` through `related_charge_id`.

## `campaigns`

**Grain:** one row per marketing campaign.

| Column | Type | Null allowed | Description |
| --- | --- | --- | --- |
| `campaign_id` | STRING | No | Unique campaign identifier |
| `campaign_name` | STRING | No | Human-readable synthetic campaign name |
| `acquisition_channel` | STRING | No | Paid advertising channel |
| `country` | STRING | No | Target country |
| `platform` | STRING | No | Target platform |
| `start_date` | DATE | No | Campaign start date |
| `end_date` | DATE | No | Campaign end date |

### Quality rules

- `campaign_id` is unique and not null.
- Organic acquisition is not represented as a paid campaign.
- Apple Search Ads campaigns target only iOS.
- `start_date` is not after `end_date`.
- Every paid user's installation date falls within the linked campaign's active
  date range.

## `marketing_spend`

**Grain:** one row per active paid campaign and UTC calendar date.

| Column | Type | Null allowed | Description |
| --- | --- | --- | --- |
| `spend_id` | STRING | No | Unique synthetic daily-spend identifier |
| `spend_date` | DATE | No | UTC reporting date |
| `campaign_id` | STRING | No | Paid campaign |
| `acquisition_channel` | STRING | No | Denormalized channel for raw-source realism |
| `country` | STRING | No | Country dimension |
| `platform` | STRING | No | Platform dimension |
| `impressions` | INTEGER | No | Delivered ad impressions |
| `clicks` | INTEGER | No | Recorded ad clicks |
| `installs` | INTEGER | No | Paid installations attributed to the campaign on the date |
| `spend_usd` | NUMERIC | No | Advertising cost in USD |

### Quality rules

- `spend_id` is unique and not null.
- The natural key (`spend_date`, `campaign_id`) is unique.
- Every `campaign_id` exists in `campaigns`.
- Channel, country and platform agree with the campaign dimension.
- Every active campaign-date is represented, including dates with zero installs.
- `installs` equals the number of paid users with the same `campaign_id` and
  `install_date`.
- `impressions`, `clicks`, `installs` and `spend_usd` are non-negative.
- `clicks` do not exceed `impressions`.
- `installs` do not exceed `clicks`.

## `experiment_assignments`

**Grain:** one row per user and experiment.

| Column | Type | Null allowed | Description |
| --- | --- | --- | --- |
| `experiment_id` | STRING | No | Experiment identifier |
| `user_id` | STRING | No | Assigned user |
| `variant` | STRING | No | `control` or `treatment` |
| `assigned_at_utc` | TIMESTAMP | No | Randomization timestamp |
| `eligibility_reason` | STRING | No | Rule that made the user eligible |

### Quality rules

- (`experiment_id`, `user_id`) is unique.
- Every `user_id` exists in `users`.
- Eligible users have their first recorded `paywall_viewed` event from
  2026-04-01 through 2026-06-30.
- Assignment occurs after installation and one second before the first
  experiment exposure.
- A user keeps one stable variant for the experiment.
- Variant balance is checked overall and by platform, country and acquisition
  channel.

## Cross-table integrity

- `users.user_id` is the parent key for events, subscriptions and assignments.
- `campaigns.campaign_id` is the parent key for paid users and marketing spend.
- Event-side copies of platform, country and app version are preserved in raw
  data so staging can detect disagreement instead of hiding it.
- Raw defects are never silently corrected in place; staging models document
  deduplication, exclusions and normalization.
