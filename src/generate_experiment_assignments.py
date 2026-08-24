"""Generate synthetic LinguaFlow paywall experiment assignments."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.generate_events import load_users
from src.generate_users import load_config
from src.validate_events import load_events


ASSIGNMENT_COLUMNS = [
    "experiment_id",
    "user_id",
    "variant",
    "assigned_at_utc",
    "eligibility_reason",
]

STRATIFICATION_COLUMNS = ["platform", "country", "acquisition_channel"]


def validate_experiment_config(config: dict[str, Any]) -> None:
    """Fail early when experiment parameters cannot produce valid assignments."""
    experiment = config["experiment"]
    start = pd.Timestamp(experiment["start_date"])
    end = pd.Timestamp(experiment["end_date"])
    if start > end:
        raise ValueError("Experiment start_date must not follow end_date")
    if int(experiment["assignment_lead_seconds"]) < 0:
        raise ValueError("assignment_lead_seconds cannot be negative")

    variants = experiment["variants"]
    if set(variants) != {"control", "treatment"}:
        raise ValueError("Experiment variants must be control and treatment")
    if not np.isclose(sum(float(value) for value in variants.values()), 1.0):
        raise ValueError("Experiment variant probabilities must sum to 1.0")
    if any(float(value) < 0 for value in variants.values()):
        raise ValueError("Experiment variant probabilities cannot be negative")

    for probability_name in [
        "trial_start_probabilities",
        "trial_to_paid_probabilities",
    ]:
        probabilities = experiment[probability_name]
        if set(probabilities) != set(variants):
            raise ValueError(f"{probability_name} must cover every variant")
        if any(not 0 <= float(value) <= 1 for value in probabilities.values()):
            raise ValueError(f"{probability_name} values must be between 0 and 1")


def first_paywall_exposures(events: pd.DataFrame) -> pd.DataFrame:
    """Return each user's first-ever recorded paywall exposure."""
    paywalls = events.loc[
        events["event_name"] == "paywall_viewed",
        ["event_id", "user_id", "event_timestamp_utc"],
    ].copy()
    paywalls["event_timestamp_utc"] = pd.to_datetime(
        paywalls["event_timestamp_utc"], utc=True
    )
    return (
        paywalls.drop_duplicates("event_id", keep="first")
        .sort_values(["user_id", "event_timestamp_utc", "event_id"])
        .drop_duplicates("user_id", keep="first")
        .sort_values("user_id")
        .reset_index(drop=True)
    )


def eligible_paywall_exposures(
    events: pd.DataFrame, config: dict[str, Any]
) -> pd.DataFrame:
    """Return each eligible user's first-ever recorded paywall exposure."""
    experiment = config["experiment"]
    first_exposures = first_paywall_exposures(events)

    start = pd.Timestamp(experiment["start_date"], tz="UTC")
    end_exclusive = pd.Timestamp(
        experiment["end_date"], tz="UTC"
    ) + pd.to_timedelta(1, unit="D")
    eligible = first_exposures.loc[
        first_exposures["event_timestamp_utc"].between(
            start, end_exclusive, inclusive="left"
        )
    ].copy()
    return eligible.sort_values("user_id").reset_index(drop=True)


def _variant_labels_for_group(
    size: int,
    variants: dict[str, float],
    rng: np.random.Generator,
) -> np.ndarray:
    """Create randomized labels with proportions balanced within one stratum."""
    names = np.array(list(variants))
    probabilities = np.array(list(variants.values()), dtype=float)
    raw_counts = probabilities * size
    counts = np.floor(raw_counts).astype(int)
    remaining = size - int(counts.sum())
    fractional = raw_counts - counts
    for _ in range(remaining):
        available = np.flatnonzero(fractional > 0)
        choice_probabilities = fractional[available]
        choice_probabilities = choice_probabilities / choice_probabilities.sum()
        chosen = int(rng.choice(available, p=choice_probabilities))
        counts[chosen] += 1
        fractional[chosen] = 0
    labels = np.repeat(names, counts)
    rng.shuffle(labels)
    return labels


def generate_experiment_assignments(
    events: pd.DataFrame,
    users: pd.DataFrame,
    config: dict[str, Any],
) -> pd.DataFrame:
    """Assign every eligible first-time paywall viewer exactly once."""
    validate_experiment_config(config)
    experiment = config["experiment"]
    exposures = eligible_paywall_exposures(events, config)

    user_fields = users[
        ["user_id", "install_timestamp_utc", *STRATIFICATION_COLUMNS]
    ].copy()
    user_fields["install_timestamp_utc"] = pd.to_datetime(
        user_fields["install_timestamp_utc"], utc=True
    )
    eligible = exposures.merge(
        user_fields,
        on="user_id",
        how="left",
        validate="one_to_one",
    )
    assert eligible["install_timestamp_utc"].notna().all(), (
        "Eligible paywall exposures contain orphan users"
    )

    rng = np.random.default_rng(
        int(config["generation"]["seed"]) + int(experiment["seed_offset"])
    )
    eligible["variant"] = ""
    for _, indexes in eligible.groupby(
        STRATIFICATION_COLUMNS, dropna=False, sort=True
    ).groups.items():
        ordered_indexes = np.array(sorted(indexes))
        eligible.loc[ordered_indexes, "variant"] = _variant_labels_for_group(
            len(ordered_indexes), experiment["variants"], rng
        )

    lead = pd.to_timedelta(
        int(experiment["assignment_lead_seconds"]), unit="s"
    )
    assignments = pd.DataFrame(
        {
            "experiment_id": experiment["experiment_id"],
            "user_id": eligible["user_id"],
            "variant": eligible["variant"],
            "assigned_at_utc": eligible["event_timestamp_utc"] - lead,
            "eligibility_reason": experiment["eligibility_reason"],
        }
    )
    return assignments.sort_values(["assigned_at_utc", "user_id"]).reset_index(
        drop=True
    )[ASSIGNMENT_COLUMNS]


def write_experiment_assignments(
    assignments: pd.DataFrame, output_path: Path
) -> None:
    """Write experiment assignments to CSV."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    assignments.to_csv(output_path, index=False, date_format="%Y-%m-%dT%H:%M:%SZ")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--events", type=Path, required=True)
    parser.add_argument("--users", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = load_config(args.config)
    events = load_events(args.events)
    users = load_users(args.users)
    assignments = generate_experiment_assignments(events, users, config)
    write_experiment_assignments(assignments, args.output)

    variant_counts = assignments["variant"].value_counts().sort_index()
    print(f"Generated {len(assignments):,} experiment assignments")
    for variant, count in variant_counts.items():
        print(f"{variant}: {count:,} ({count / len(assignments):.2%})")
    print(f"Output: {args.output}")


if __name__ == "__main__":
    main()
