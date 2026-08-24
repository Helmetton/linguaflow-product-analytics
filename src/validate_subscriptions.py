"""Validate LinguaFlow subscription lifecycle events."""

from __future__ import annotations

import argparse
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.generate_events import load_users
from src.generate_experiment_assignments import first_paywall_exposures
from src.generate_subscriptions import (
    SUBSCRIPTION_COLUMNS,
    SUBSCRIPTION_EVENT_TYPES,
    validate_subscriptions_config,
)
from src.generate_users import load_config
from src.validate_events import load_events
from src.validate_experiment_assignments import load_experiment_assignments


def load_subscriptions(path: Path) -> pd.DataFrame:
    """Load subscription events with stable analytical types."""
    subscriptions = pd.read_csv(
        path,
        dtype={
            "subscription_event_id": "string",
            "subscription_id": "string",
            "user_id": "string",
            "event_type": "string",
            "plan_type": "string",
            "amount_usd": "float64",
            "currency": "string",
            "related_charge_id": "string",
            "payment_status": "string",
        },
    )
    subscriptions["event_timestamp_utc"] = pd.to_datetime(
        subscriptions["event_timestamp_utc"], utc=True
    )
    return subscriptions


def _validate_lifecycle_sequence(group: pd.DataFrame, config: dict[str, Any]) -> None:
    """Validate event ordering and billing timing for one subscription."""
    ordered = group.sort_values(
        ["event_timestamp_utc", "subscription_event_id"]
    ).reset_index(drop=True)
    event_types = ordered["event_type"].tolist()
    assert event_types[0] == "trial_started", (
        "Every subscription must begin with trial_started"
    )
    assert event_types.count("trial_started") == 1, (
        "A subscription cannot start multiple trials"
    )
    assert event_types.count("charge") <= 1, (
        "A subscription cannot contain multiple first charges"
    )
    assert ordered["user_id"].nunique() == 1, (
        "A subscription belongs to multiple users"
    )
    assert ordered["plan_type"].nunique() == 1, (
        "A subscription changes plan inside one lifecycle"
    )
    assert ordered["event_timestamp_utc"].is_monotonic_increasing, (
        "Subscription timestamps are not ordered"
    )

    trial_started_at = ordered.loc[0, "event_timestamp_utc"]
    trial_end = trial_started_at + pd.to_timedelta(
        int(config["subscriptions"]["trial_days"]), unit="D"
    )
    if len(ordered) == 1:
        return

    second_type = event_types[1]
    assert second_type in {"charge", "expired"}, (
        "A trial must next charge, expire, or remain right-censored"
    )
    assert ordered.loc[1, "event_timestamp_utc"] == trial_end, (
        "The first post-trial event must occur at the configured trial end"
    )
    if second_type == "expired":
        assert len(ordered) == 2, "Events found after an expired trial"
        return

    state = "paid"
    expected_expiry: pd.Timestamp | None = None
    previous_payment_at = ordered.loc[1, "event_timestamp_utc"]
    plan_type = str(ordered.loc[0, "plan_type"])
    billing_days = int(
        config["subscriptions"]["plans"][plan_type]["billing_cycle_days"]
    )
    for row in ordered.iloc[2:].itertuples(index=False):
        if state == "paid":
            assert row.event_type in {"renewal", "cancelled", "refund"}, (
                "Invalid event after a successful payment"
            )
            if row.event_type == "renewal":
                assert plan_type == "monthly", "Annual plans cannot renew in-window"
                expected_renewal = previous_payment_at + pd.to_timedelta(
                    billing_days, unit="D"
                )
                assert row.event_timestamp_utc == expected_renewal, (
                    "Renewal does not match the billing cycle"
                )
                previous_payment_at = row.event_timestamp_utc
            elif row.event_type == "cancelled":
                expected_expiry = previous_payment_at + pd.to_timedelta(
                    billing_days, unit="D"
                )
                assert previous_payment_at < row.event_timestamp_utc < expected_expiry, (
                    "Cancellation must occur during the active paid period"
                )
                state = "cancelled"
            else:
                expected_expiry = row.event_timestamp_utc + pd.to_timedelta(
                    1, unit="s"
                )
                state = "refunded"
        elif state in {"cancelled", "refunded"}:
            assert row.event_type == "expired", (
                "Cancellation or refund must be followed by expiry"
            )
            assert row.event_timestamp_utc == expected_expiry, (
                "Expiry timestamp does not match cancellation or refund logic"
            )
            state = "expired"
        else:
            raise AssertionError("Events found after subscription expiry")

    assert state not in {"cancelled", "refunded"}, (
        "Cancellation or refund is missing its expiry event"
    )


def validate_subscriptions(
    subscription_events: pd.DataFrame,
    events: pd.DataFrame,
    users: pd.DataFrame,
    assignments: pd.DataFrame,
    config: dict[str, Any],
) -> dict[str, int | float]:
    """Assert subscription integrity and return a compact quality profile."""
    validate_subscriptions_config(config)
    missing_columns = set(SUBSCRIPTION_COLUMNS) - set(subscription_events.columns)
    assert not missing_columns, f"Missing subscription columns: {missing_columns}"

    subscription_events = subscription_events.copy()
    subscription_events["event_timestamp_utc"] = pd.to_datetime(
        subscription_events["event_timestamp_utc"], utc=True
    )
    required = [
        "subscription_event_id",
        "subscription_id",
        "user_id",
        "event_timestamp_utc",
        "event_type",
        "plan_type",
        "currency",
    ]
    assert subscription_events[required].notna().all().all(), (
        "Null required subscription values found"
    )
    assert subscription_events["subscription_event_id"].is_unique, (
        "Duplicate subscription event IDs found"
    )
    assert set(subscription_events["event_type"]).issubset(
        SUBSCRIPTION_EVENT_TYPES
    ), "Unknown subscription event types found"
    assert set(subscription_events["plan_type"]).issubset({"monthly", "annual"}), (
        "Unexpected subscription plans found"
    )
    assert set(subscription_events["currency"]) == {"USD"}, (
        "Unexpected subscription currencies found"
    )

    observation_end_exclusive = pd.Timestamp(
        config["subscriptions"]["observation_end_date"], tz="UTC"
    ) + pd.to_timedelta(1, unit="D")
    assert (
        subscription_events["event_timestamp_utc"] < observation_end_exclusive
    ).all(), "Subscription events found after the observation window"

    user_fields = users[["user_id", "install_timestamp_utc"]].copy()
    user_fields["install_timestamp_utc"] = pd.to_datetime(
        user_fields["install_timestamp_utc"], utc=True
    )
    enriched = subscription_events.merge(
        user_fields,
        on="user_id",
        how="left",
        validate="many_to_one",
    )
    assert enriched["install_timestamp_utc"].notna().all(), (
        "Orphan subscription users found"
    )
    assert (
        enriched["event_timestamp_utc"] >= enriched["install_timestamp_utc"]
    ).all(), "Subscription events before installation found"

    financial = subscription_events["event_type"].isin(
        ["charge", "renewal", "refund"]
    )
    assert subscription_events.loc[financial, "amount_usd"].notna().all(), (
        "Financial events are missing amounts"
    )
    assert (subscription_events.loc[financial, "amount_usd"] > 0).all(), (
        "Financial amounts must be positive"
    )
    assert subscription_events.loc[~financial, "amount_usd"].isna().all(), (
        "Non-financial events must have null amounts"
    )
    assert (
        subscription_events.loc[financial, "payment_status"] == "succeeded"
    ).all(), "Financial events must have succeeded payment status"
    assert subscription_events.loc[~financial, "payment_status"].isna().all(), (
        "Non-financial events must have null payment status"
    )

    expected_amounts = subscription_events["plan_type"].map(
        {
            plan: float(values["amount_usd"])
            for plan, values in config["subscriptions"]["plans"].items()
        }
    )
    assert np.isclose(
        subscription_events.loc[financial, "amount_usd"],
        expected_amounts.loc[financial],
    ).all(), "Financial amounts disagree with plan prices"

    refunds = subscription_events.loc[
        subscription_events["event_type"] == "refund"
    ].copy()
    non_refunds = subscription_events["event_type"] != "refund"
    assert subscription_events.loc[non_refunds, "related_charge_id"].isna().all(), (
        "Only refunds may reference a related charge"
    )
    assert refunds["related_charge_id"].notna().all(), (
        "Refunds must reference a related charge"
    )
    payments = subscription_events.loc[
        subscription_events["event_type"].isin(["charge", "renewal"]),
        [
            "subscription_event_id",
            "subscription_id",
            "plan_type",
            "amount_usd",
            "event_timestamp_utc",
        ],
    ].rename(
        columns={
            "subscription_event_id": "related_charge_id",
            "subscription_id": "payment_subscription_id",
            "plan_type": "payment_plan_type",
            "amount_usd": "payment_amount_usd",
            "event_timestamp_utc": "payment_timestamp_utc",
        }
    )
    linked_refunds = refunds.merge(
        payments,
        on="related_charge_id",
        how="left",
        validate="many_to_one",
    )
    assert linked_refunds["payment_subscription_id"].notna().all(), (
        "Refund references an unknown successful payment"
    )
    assert (
        linked_refunds["subscription_id"]
        == linked_refunds["payment_subscription_id"]
    ).all(), "Refund references another subscription"
    assert (
        linked_refunds["plan_type"] == linked_refunds["payment_plan_type"]
    ).all(), "Refund plan disagrees with its payment"
    assert np.isclose(
        linked_refunds["amount_usd"], linked_refunds["payment_amount_usd"]
    ).all(), "Refund amount disagrees with its payment"
    assert (
        linked_refunds["event_timestamp_utc"]
        > linked_refunds["payment_timestamp_utc"]
    ).all(), "Refund does not occur after its payment"

    first_exposures = first_paywall_exposures(events).rename(
        columns={"event_timestamp_utc": "paywall_viewed_at_utc"}
    )
    trials = subscription_events.loc[
        subscription_events["event_type"] == "trial_started",
        ["subscription_id", "user_id", "event_timestamp_utc"],
    ].merge(
        first_exposures[["user_id", "paywall_viewed_at_utc"]],
        on="user_id",
        how="left",
        validate="one_to_one",
    )
    assert trials["paywall_viewed_at_utc"].notna().all(), (
        "Trial starter has no first paywall exposure"
    )
    expected_trial_delay = pd.to_timedelta(
        int(config["subscriptions"]["trial_start_delay_minutes"]), unit="m"
    )
    assert (
        trials["event_timestamp_utc"]
        == trials["paywall_viewed_at_utc"] + expected_trial_delay
    ).all(), "Trial does not start at the configured time after paywall exposure"

    for _, lifecycle in subscription_events.groupby("subscription_id"):
        _validate_lifecycle_sequence(lifecycle, config)

    annual_renewals = subscription_events.loc[
        (subscription_events["plan_type"] == "annual")
        & (subscription_events["event_type"] == "renewal")
    ]
    assert annual_renewals.empty, "Annual renewals cannot occur in this window"

    assignment_users = set(assignments["user_id"])
    experiment_trials = trials.loc[trials["user_id"].isin(assignment_users)]
    assert set(experiment_trials["user_id"]).issubset(assignment_users), (
        "Experiment trial users are missing assignments"
    )

    trial_users = set(trials["user_id"])
    paid_users = set(
        subscription_events.loc[
            subscription_events["event_type"] == "charge", "user_id"
        ]
    )
    experiment_outcomes = assignments[["user_id", "variant"]].copy()
    experiment_outcomes["trial_started"] = experiment_outcomes["user_id"].isin(
        trial_users
    )
    experiment_outcomes["paid"] = experiment_outcomes["user_id"].isin(
        paid_users
    )
    outcome_profile: dict[str, float] = {}
    for variant, variant_assignments in experiment_outcomes.groupby("variant"):
        assigned_count = len(variant_assignments)
        trial_count = int(variant_assignments["trial_started"].sum())
        paid_count = int(variant_assignments["paid"].sum())
        trial_rate = trial_count / assigned_count
        trial_target = float(
            config["experiment"]["trial_start_probabilities"][variant]
        )
        trial_tolerance = max(
            0.03,
            5 * math.sqrt(trial_target * (1 - trial_target) / assigned_count),
        )
        assert abs(trial_rate - trial_target) <= trial_tolerance, (
            f"{variant} trial-start rate is inconsistent with configuration"
        )

        trial_to_paid = paid_count / trial_count
        paid_target = float(
            config["experiment"]["trial_to_paid_probabilities"][variant]
        )
        paid_tolerance = max(
            0.05,
            5 * math.sqrt(paid_target * (1 - paid_target) / trial_count),
        )
        assert abs(trial_to_paid - paid_target) <= paid_tolerance, (
            f"{variant} trial-to-paid rate is inconsistent with configuration"
        )
        outcome_profile[f"{variant}_trial_rate"] = trial_rate
        outcome_profile[f"{variant}_trial_to_paid_rate"] = trial_to_paid
        outcome_profile[f"{variant}_paywall_to_paid_rate"] = (
            paid_count / assigned_count
        )

    gross_mask = subscription_events["event_type"].isin(["charge", "renewal"])
    refund_mask = subscription_events["event_type"] == "refund"
    gross_revenue = float(subscription_events.loc[gross_mask, "amount_usd"].sum())
    refund_value = float(subscription_events.loc[refund_mask, "amount_usd"].sum())
    paid_subscriptions = subscription_events.loc[
        subscription_events["event_type"] == "charge", "subscription_id"
    ].nunique()

    return {
        "row_count": int(len(subscription_events)),
        "subscription_count": int(subscription_events["subscription_id"].nunique()),
        "paid_subscription_count": int(paid_subscriptions),
        "renewal_count": int((subscription_events["event_type"] == "renewal").sum()),
        "refund_count": int(refund_mask.sum()),
        "gross_revenue_usd": gross_revenue,
        "refund_value_usd": refund_value,
        "net_revenue_usd": gross_revenue - refund_value,
        **outcome_profile,
    }


def validate_subscriptions_file(
    subscriptions_path: Path,
    events_path: Path,
    users_path: Path,
    assignments_path: Path,
    config_path: Path,
) -> list[str]:
    """Validate generated CSV files and return readable results."""
    subscription_events = load_subscriptions(subscriptions_path)
    events = load_events(events_path)
    users = load_users(users_path)
    assignments = load_experiment_assignments(assignments_path)
    config = load_config(config_path)
    profile = validate_subscriptions(
        subscription_events, events, users, assignments, config
    )
    return [
        f"PASS: subscription event rows = {profile['row_count']:,}",
        f"PASS: subscriptions = {profile['subscription_count']:,}",
        f"PASS: paid subscriptions = {profile['paid_subscription_count']:,}",
        f"PASS: monthly renewals = {profile['renewal_count']:,}",
        f"PASS: refunds = {profile['refund_count']:,}",
        f"PASS: gross revenue = ${profile['gross_revenue_usd']:,.2f}",
        f"PASS: refund value = ${profile['refund_value_usd']:,.2f}",
        f"PASS: net revenue = ${profile['net_revenue_usd']:,.2f}",
        (
            "PASS: control funnel = "
            f"{profile['control_trial_rate']:.2%} trial, "
            f"{profile['control_trial_to_paid_rate']:.2%} trial-to-paid, "
            f"{profile['control_paywall_to_paid_rate']:.2%} paywall-to-paid"
        ),
        (
            "PASS: treatment funnel = "
            f"{profile['treatment_trial_rate']:.2%} trial, "
            f"{profile['treatment_trial_to_paid_rate']:.2%} trial-to-paid, "
            f"{profile['treatment_paywall_to_paid_rate']:.2%} paywall-to-paid"
        ),
        "PASS: lifecycle order, payment amounts, and refund links are valid",
        "PASS: no subscription event exceeds the observation window",
    ]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--subscriptions", type=Path, required=True)
    parser.add_argument("--events", type=Path, required=True)
    parser.add_argument("--users", type=Path, required=True)
    parser.add_argument("--assignments", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    for result in validate_subscriptions_file(
        args.subscriptions,
        args.events,
        args.users,
        args.assignments,
        args.config,
    ):
        print(result)


if __name__ == "__main__":
    main()
