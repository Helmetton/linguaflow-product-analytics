"""Generate synthetic LinguaFlow subscription lifecycle events."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.generate_events import load_users
from src.generate_experiment_assignments import first_paywall_exposures
from src.generate_users import load_config
from src.validate_events import load_events
from src.validate_experiment_assignments import load_experiment_assignments


SUBSCRIPTION_COLUMNS = [
    "subscription_event_id",
    "subscription_id",
    "user_id",
    "event_timestamp_utc",
    "event_type",
    "plan_type",
    "amount_usd",
    "currency",
    "related_charge_id",
    "payment_status",
]

SUBSCRIPTION_EVENT_TYPES = {
    "trial_started",
    "charge",
    "renewal",
    "cancelled",
    "expired",
    "refund",
}


def _validate_probability(name: str, value: float) -> None:
    if not 0 <= float(value) <= 1:
        raise ValueError(f"{name} must be between 0 and 1")


def validate_subscriptions_config(config: dict[str, Any]) -> None:
    """Fail early when subscription parameters are invalid."""
    subscriptions = config["subscriptions"]
    if int(subscriptions["trial_days"]) <= 0:
        raise ValueError("trial_days must be positive")
    if int(subscriptions["trial_start_delay_minutes"]) < 0:
        raise ValueError("trial_start_delay_minutes cannot be negative")

    for probability_name in [
        "baseline_trial_start_probability",
        "baseline_trial_to_paid_probability",
        "monthly_renewal_probability",
        "first_charge_refund_probability",
        "renewal_refund_probability",
    ]:
        _validate_probability(probability_name, subscriptions[probability_name])

    plan_probabilities = subscriptions["plan_probabilities"]
    if set(plan_probabilities) != {"monthly", "annual"}:
        raise ValueError("Plan probabilities must cover monthly and annual")
    if not np.isclose(sum(plan_probabilities.values()), 1.0):
        raise ValueError("Plan probabilities must sum to 1.0")
    if any(float(value) < 0 for value in plan_probabilities.values()):
        raise ValueError("Plan probabilities cannot be negative")

    plans = subscriptions["plans"]
    if set(plans) != set(plan_probabilities):
        raise ValueError("Plan definitions must cover monthly and annual")
    for plan, values in plans.items():
        if float(values["amount_usd"]) <= 0:
            raise ValueError(f"Plan amount must be positive for {plan}")
        if int(values["billing_cycle_days"]) <= 0:
            raise ValueError(f"Billing cycle must be positive for {plan}")

    for range_name in ["refund_delay_days", "cancellation_days_before_expiry"]:
        values = subscriptions[range_name]
        if int(values["minimum"]) < 0:
            raise ValueError(f"{range_name} minimum cannot be negative")
        if int(values["minimum"]) > int(values["maximum"]):
            raise ValueError(f"{range_name} minimum cannot exceed maximum")

    monthly_cycle = int(plans["monthly"]["billing_cycle_days"])
    if int(subscriptions["refund_delay_days"]["maximum"]) >= monthly_cycle:
        raise ValueError("Refund delay must be shorter than the monthly cycle")
    if (
        int(subscriptions["cancellation_days_before_expiry"]["maximum"])
        >= monthly_cycle
    ):
        raise ValueError("Cancellation lead must be shorter than the monthly cycle")


def _add_lifecycle_event(
    records: list[dict[str, Any]],
    event_number: int,
    subscription_id: str,
    user_id: str,
    event_timestamp: pd.Timestamp,
    event_type: str,
    plan_type: str,
    amount_usd: float | None = None,
    related_charge_id: str | None = None,
) -> str:
    """Append one lifecycle event and return its unique event ID."""
    event_id = f"subevt_{event_number:08d}"
    financial = event_type in {"charge", "renewal", "refund"}
    records.append(
        {
            "subscription_event_id": event_id,
            "subscription_id": subscription_id,
            "user_id": user_id,
            "event_timestamp_utc": event_timestamp,
            "event_type": event_type,
            "plan_type": plan_type,
            "amount_usd": amount_usd,
            "currency": "USD",
            "related_charge_id": related_charge_id,
            "payment_status": "succeeded" if financial else None,
        }
    )
    return event_id


def generate_subscriptions(
    events: pd.DataFrame,
    users: pd.DataFrame,
    assignments: pd.DataFrame,
    config: dict[str, Any],
) -> pd.DataFrame:
    """Generate deterministic trial, payment, and access lifecycle events."""
    validate_subscriptions_config(config)
    subscriptions = config["subscriptions"]
    experiment = config["experiment"]
    rng = np.random.default_rng(
        int(config["generation"]["seed"]) + int(subscriptions["seed_offset"])
    )

    exposures = first_paywall_exposures(events)
    assert exposures["user_id"].isin(users["user_id"]).all(), (
        "First paywall exposures contain orphan users"
    )
    exposures = exposures.merge(
        assignments[["user_id", "variant"]],
        on="user_id",
        how="left",
        validate="one_to_one",
    ).sort_values("user_id").reset_index(drop=True)

    observation_end_exclusive = pd.Timestamp(
        subscriptions["observation_end_date"], tz="UTC"
    ) + pd.to_timedelta(1, unit="D")
    trial_delay = pd.to_timedelta(
        int(subscriptions["trial_start_delay_minutes"]), unit="m"
    )
    exposures["trial_started_at"] = exposures["event_timestamp_utc"] + trial_delay
    exposures = exposures.loc[
        exposures["trial_started_at"] < observation_end_exclusive
    ].copy()

    trial_probabilities = exposures["variant"].map(
        experiment["trial_start_probabilities"]
    ).fillna(float(subscriptions["baseline_trial_start_probability"]))
    trial_starters = exposures.loc[
        rng.random(len(exposures)) < trial_probabilities
    ].copy()

    plan_names = np.array(list(subscriptions["plan_probabilities"]))
    plan_probabilities = np.array(
        list(subscriptions["plan_probabilities"].values()), dtype=float
    )
    trial_starters["plan_type"] = rng.choice(
        plan_names, size=len(trial_starters), p=plan_probabilities
    )
    paid_probabilities = trial_starters["variant"].map(
        experiment["trial_to_paid_probabilities"]
    ).fillna(float(subscriptions["baseline_trial_to_paid_probability"]))
    trial_starters["will_pay"] = rng.random(len(trial_starters)) < paid_probabilities

    records: list[dict[str, Any]] = []
    event_number = 1
    for subscription_number, trial in enumerate(
        trial_starters.itertuples(index=False), start=1
    ):
        subscription_id = f"sub_{subscription_number:07d}"
        trial_started_at = pd.Timestamp(trial.trial_started_at)
        plan_type = str(trial.plan_type)
        plan = subscriptions["plans"][plan_type]
        amount = float(plan["amount_usd"])

        _add_lifecycle_event(
            records,
            event_number,
            subscription_id,
            trial.user_id,
            trial_started_at,
            "trial_started",
            plan_type,
        )
        event_number += 1

        trial_end = trial_started_at + pd.to_timedelta(
            int(subscriptions["trial_days"]), unit="D"
        )
        if trial_end >= observation_end_exclusive:
            continue
        if not trial.will_pay:
            _add_lifecycle_event(
                records,
                event_number,
                subscription_id,
                trial.user_id,
                trial_end,
                "expired",
                plan_type,
            )
            event_number += 1
            continue

        current_payment_id = _add_lifecycle_event(
            records,
            event_number,
            subscription_id,
            trial.user_id,
            trial_end,
            "charge",
            plan_type,
            amount,
        )
        event_number += 1
        current_payment_at = trial_end

        if rng.random() < float(
            subscriptions["first_charge_refund_probability"]
        ):
            refund_days = int(
                rng.integers(
                    int(subscriptions["refund_delay_days"]["minimum"]),
                    int(subscriptions["refund_delay_days"]["maximum"]) + 1,
                )
            )
            refund_at = current_payment_at + pd.to_timedelta(refund_days, unit="D")
            expired_at = refund_at + pd.to_timedelta(1, unit="s")
            if expired_at < observation_end_exclusive:
                _add_lifecycle_event(
                    records,
                    event_number,
                    subscription_id,
                    trial.user_id,
                    refund_at,
                    "refund",
                    plan_type,
                    amount,
                    current_payment_id,
                )
                event_number += 1
                _add_lifecycle_event(
                    records,
                    event_number,
                    subscription_id,
                    trial.user_id,
                    expired_at,
                    "expired",
                    plan_type,
                )
                event_number += 1
                continue

        if plan_type == "annual":
            continue

        billing_cycle_days = int(plan["billing_cycle_days"])
        next_billing_at = current_payment_at + pd.to_timedelta(
            billing_cycle_days, unit="D"
        )
        while next_billing_at < observation_end_exclusive:
            if rng.random() >= float(
                subscriptions["monthly_renewal_probability"]
            ):
                cancellation_range = subscriptions[
                    "cancellation_days_before_expiry"
                ]
                cancellation_lead = int(
                    rng.integers(
                        int(cancellation_range["minimum"]),
                        int(cancellation_range["maximum"]) + 1,
                    )
                )
                cancelled_at = next_billing_at - pd.to_timedelta(
                    cancellation_lead, unit="D"
                )
                _add_lifecycle_event(
                    records,
                    event_number,
                    subscription_id,
                    trial.user_id,
                    cancelled_at,
                    "cancelled",
                    plan_type,
                )
                event_number += 1
                _add_lifecycle_event(
                    records,
                    event_number,
                    subscription_id,
                    trial.user_id,
                    next_billing_at,
                    "expired",
                    plan_type,
                )
                event_number += 1
                break

            current_payment_id = _add_lifecycle_event(
                records,
                event_number,
                subscription_id,
                trial.user_id,
                next_billing_at,
                "renewal",
                plan_type,
                amount,
            )
            event_number += 1
            current_payment_at = next_billing_at

            if rng.random() < float(subscriptions["renewal_refund_probability"]):
                refund_days = int(
                    rng.integers(
                        int(subscriptions["refund_delay_days"]["minimum"]),
                        int(subscriptions["refund_delay_days"]["maximum"]) + 1,
                    )
                )
                refund_at = current_payment_at + pd.to_timedelta(
                    refund_days, unit="D"
                )
                expired_at = refund_at + pd.to_timedelta(1, unit="s")
                if expired_at < observation_end_exclusive:
                    _add_lifecycle_event(
                        records,
                        event_number,
                        subscription_id,
                        trial.user_id,
                        refund_at,
                        "refund",
                        plan_type,
                        amount,
                        current_payment_id,
                    )
                    event_number += 1
                    _add_lifecycle_event(
                        records,
                        event_number,
                        subscription_id,
                        trial.user_id,
                        expired_at,
                        "expired",
                        plan_type,
                    )
                    event_number += 1
                    break

            next_billing_at = current_payment_at + pd.to_timedelta(
                billing_cycle_days, unit="D"
            )

    result = pd.DataFrame(records, columns=SUBSCRIPTION_COLUMNS)
    return result.sort_values(
        ["event_timestamp_utc", "subscription_event_id"]
    ).reset_index(drop=True)


def write_subscriptions(subscriptions: pd.DataFrame, output_path: Path) -> None:
    """Write subscription lifecycle events to CSV."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    subscriptions.to_csv(output_path, index=False, date_format="%Y-%m-%dT%H:%M:%SZ")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--events", type=Path, required=True)
    parser.add_argument("--users", type=Path, required=True)
    parser.add_argument("--assignments", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = load_config(args.config)
    events = load_events(args.events)
    users = load_users(args.users)
    assignments = load_experiment_assignments(args.assignments)
    subscription_events = generate_subscriptions(
        events, users, assignments, config
    )
    write_subscriptions(subscription_events, args.output)

    event_counts = subscription_events["event_type"].value_counts()
    print(f"Generated {len(subscription_events):,} subscription event rows")
    print(f"Subscriptions: {subscription_events['subscription_id'].nunique():,}")
    for event_type in sorted(SUBSCRIPTION_EVENT_TYPES):
        print(f"{event_type}: {int(event_counts.get(event_type, 0)):,}")
    print(f"Output: {args.output}")


if __name__ == "__main__":
    main()
