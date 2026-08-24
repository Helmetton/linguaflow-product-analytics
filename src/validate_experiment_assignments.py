"""Validate LinguaFlow paywall experiment assignments."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import pandas as pd

from src.generate_events import load_users
from src.generate_experiment_assignments import (
    ASSIGNMENT_COLUMNS,
    STRATIFICATION_COLUMNS,
    eligible_paywall_exposures,
    validate_experiment_config,
)
from src.generate_users import load_config
from src.validate_events import load_events


def load_experiment_assignments(path: Path) -> pd.DataFrame:
    """Load experiment assignments with stable analytical types."""
    assignments = pd.read_csv(
        path,
        dtype={
            "experiment_id": "string",
            "user_id": "string",
            "variant": "string",
            "eligibility_reason": "string",
        },
    )
    assignments["assigned_at_utc"] = pd.to_datetime(
        assignments["assigned_at_utc"], utc=True
    )
    return assignments


def validate_experiment_assignments(
    assignments: pd.DataFrame,
    events: pd.DataFrame,
    users: pd.DataFrame,
    config: dict[str, Any],
) -> dict[str, int | float]:
    """Assert assignment integrity and return a compact quality profile."""
    validate_experiment_config(config)
    experiment = config["experiment"]
    missing_columns = set(ASSIGNMENT_COLUMNS) - set(assignments.columns)
    assert not missing_columns, f"Missing assignment columns: {missing_columns}"

    assignments = assignments.copy()
    assignments["assigned_at_utc"] = pd.to_datetime(
        assignments["assigned_at_utc"], utc=True
    )
    required_columns = [
        "experiment_id",
        "user_id",
        "variant",
        "assigned_at_utc",
        "eligibility_reason",
    ]
    assert assignments[required_columns].notna().all().all(), (
        "Null required assignment values found"
    )
    assert not assignments.duplicated(["experiment_id", "user_id"]).any(), (
        "Duplicate user-experiment assignments found"
    )
    assert set(assignments["experiment_id"]) == {experiment["experiment_id"]}, (
        "Unexpected experiment IDs found"
    )
    assert set(assignments["variant"]) == set(experiment["variants"]), (
        "Unexpected or missing experiment variants found"
    )
    assert set(assignments["eligibility_reason"]) == {
        experiment["eligibility_reason"]
    }, "Unexpected eligibility reasons found"

    exposures = eligible_paywall_exposures(events, config).rename(
        columns={"event_timestamp_utc": "exposed_at_utc"}
    )
    coverage = exposures[["user_id"]].merge(
        assignments[["user_id"]],
        on="user_id",
        how="outer",
        indicator=True,
        validate="one_to_one",
    )
    assert (coverage["_merge"] == "both").all(), (
        "Eligible paywall viewers and assignments do not match exactly"
    )

    timing = assignments.merge(
        exposures[["user_id", "exposed_at_utc"]],
        on="user_id",
        how="left",
        validate="one_to_one",
    )
    lead = pd.to_timedelta(
        int(experiment["assignment_lead_seconds"]), unit="s"
    )
    assert (timing["assigned_at_utc"] == timing["exposed_at_utc"] - lead).all(), (
        "Assignments do not occur at the configured time before exposure"
    )

    user_fields = users[
        ["user_id", "install_timestamp_utc", *STRATIFICATION_COLUMNS]
    ].copy()
    user_fields["install_timestamp_utc"] = pd.to_datetime(
        user_fields["install_timestamp_utc"], utc=True
    )
    enriched = timing.merge(
        user_fields,
        on="user_id",
        how="left",
        validate="one_to_one",
    )
    assert enriched["install_timestamp_utc"].notna().all(), (
        "Orphan assignment users found"
    )
    assert (
        enriched["assigned_at_utc"] >= enriched["install_timestamp_utc"]
    ).all(), "Assignments before installation found"
    assert (enriched["assigned_at_utc"] <= enriched["exposed_at_utc"]).all(), (
        "Exposure before assignment found"
    )

    variant_counts = assignments["variant"].value_counts()
    total = len(assignments)
    for variant, expected_share in experiment["variants"].items():
        actual_share = int(variant_counts.get(variant, 0)) / total
        assert abs(actual_share - float(expected_share)) <= 0.03, (
            f"Overall {variant} allocation is imbalanced"
        )

    stratum_counts = (
        enriched.groupby([*STRATIFICATION_COLUMNS, "variant"])
        .size()
        .unstack(fill_value=0)
    )
    stratum_difference = (
        stratum_counts.get("control", 0) - stratum_counts.get("treatment", 0)
    ).abs()
    assert (stratum_difference <= 1).all(), (
        "Variant assignment is imbalanced within a randomization stratum"
    )

    maximum_dimension_imbalance = 0.0
    for dimension in STRATIFICATION_COLUMNS:
        dimension_counts = (
            enriched.groupby([dimension, "variant"]).size().unstack(fill_value=0)
        )
        dimension_shares = dimension_counts.div(
            dimension_counts.sum(axis=1), axis=0
        )
        maximum_dimension_imbalance = max(
            maximum_dimension_imbalance,
            float((dimension_shares["control"] - 0.5).abs().max()),
        )
    assert maximum_dimension_imbalance <= 0.05, (
        "Variant assignment is imbalanced in a key user dimension"
    )

    return {
        "assignment_count": total,
        "control_count": int(variant_counts.get("control", 0)),
        "treatment_count": int(variant_counts.get("treatment", 0)),
        "maximum_dimension_imbalance": maximum_dimension_imbalance,
    }


def validate_experiment_assignments_file(
    assignments_path: Path,
    events_path: Path,
    users_path: Path,
    config_path: Path,
) -> list[str]:
    """Validate generated CSV files and return readable results."""
    assignments = load_experiment_assignments(assignments_path)
    events = load_events(events_path)
    users = load_users(users_path)
    config = load_config(config_path)
    profile = validate_experiment_assignments(assignments, events, users, config)
    return [
        f"PASS: eligible assignments = {profile['assignment_count']:,}",
        f"PASS: control assignments = {profile['control_count']:,}",
        f"PASS: treatment assignments = {profile['treatment_count']:,}",
        "PASS: every eligible first paywall viewer is assigned exactly once",
        "PASS: assignments occur after installation and before exposure",
        "PASS: variant balance is valid overall and by key dimensions",
    ]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assignments", type=Path, required=True)
    parser.add_argument("--events", type=Path, required=True)
    parser.add_argument("--users", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    for result in validate_experiment_assignments_file(
        args.assignments,
        args.events,
        args.users,
        args.config,
    ):
        print(result)


if __name__ == "__main__":
    main()
