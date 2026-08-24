"""Validate LinguaFlow events against the Sprint 2 data contract."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import pandas as pd

from src.generate_events import EVENT_COLUMNS, EVENT_NAMES, load_users
from src.generate_users import load_config


def load_events(path: Path) -> pd.DataFrame:
    """Load an events CSV using stable analytical types."""
    events = pd.read_csv(
        path,
        dtype={
            "event_id": "string",
            "user_id": "string",
            "session_id": "string",
            "event_name": "string",
            "platform": "string",
            "country": "string",
            "app_version": "string",
            "event_properties": "string",
        },
    )
    events["event_timestamp_utc"] = pd.to_datetime(
        events["event_timestamp_utc"], utc=True
    )
    events["ingested_at_utc"] = pd.to_datetime(events["ingested_at_utc"], utc=True)
    events["event_date"] = pd.to_datetime(events["event_date"])
    return events


def _property_value(serialized: str, key: str) -> Any:
    return json.loads(serialized)[key]


def validate_events(
    events: pd.DataFrame, users: pd.DataFrame, config: dict[str, Any]
) -> dict[str, int | float]:
    """Assert contract rules and return a compact quality profile."""
    missing_columns = set(EVENT_COLUMNS) - set(events.columns)
    assert not missing_columns, f"Missing event columns: {sorted(missing_columns)}"

    events = events.copy()
    events["event_timestamp_utc"] = pd.to_datetime(
        events["event_timestamp_utc"], utc=True
    )
    events["ingested_at_utc"] = pd.to_datetime(events["ingested_at_utc"], utc=True)
    events["event_date"] = pd.to_datetime(events["event_date"])

    assert events["event_id"].notna().all(), "Null event_id values found"
    assert events["user_id"].notna().all(), "Null user_id values found"
    assert events["session_id"].notna().all(), "Null session_id values found"
    assert set(events["event_name"]).issubset(EVENT_NAMES), "Unknown event names found"

    normalized_users = users.copy()
    normalized_users["install_timestamp_utc"] = pd.to_datetime(
        normalized_users["install_timestamp_utc"], utc=True
    )
    parent = normalized_users.set_index("user_id")[
        ["install_timestamp_utc", "platform", "country"]
    ]
    enriched = events.join(parent, on="user_id", rsuffix="_user")

    assert enriched["install_timestamp_utc"].notna().all(), "Orphan event users found"
    assert (
        enriched["event_timestamp_utc"] >= enriched["install_timestamp_utc"]
    ).all(), "Events before installation found"
    assert (
        events["event_date"].dt.date == events["event_timestamp_utc"].dt.date
    ).all(), "event_date does not match event_timestamp_utc"
    assert (
        events["ingested_at_utc"] >= events["event_timestamp_utc"]
    ).all(), "Ingestion timestamps before event timestamps found"
    assert (enriched["platform"] == enriched["platform_user"]).all(), (
        "Event platform disagrees with users"
    )
    assert (enriched["country"] == enriched["country_user"]).all(), (
        "Event country disagrees with users"
    )

    clean = events.drop_duplicates("event_id", keep="first").copy()
    session_owners = clean.groupby("session_id").agg(
        users=("user_id", "nunique"),
        platforms=("platform", "nunique"),
    )
    assert (session_owners["users"] == 1).all(), "A session belongs to multiple users"
    assert (session_owners["platforms"] == 1).all(), (
        "A session belongs to multiple platforms"
    )

    ordered_sessions = clean.sort_values(
        ["session_id", "event_timestamp_utc"]
    ).copy()
    ordered_sessions["within_session_gap"] = ordered_sessions.groupby(
        "session_id"
    )["event_timestamp_utc"].diff()
    assert (
        ordered_sessions["within_session_gap"].dropna()
        < pd.Timedelta(30, unit="m")
    ).all(), "A generated session contains a gap of 30 minutes or more"

    session_first_events = (
        clean.sort_values("event_timestamp_utc")
        .groupby("session_id", as_index=False)
        .first()
    )
    assert (session_first_events["event_name"] == "app_open").all(), (
        "Every session must begin with app_open"
    )

    onboarding_steps = clean.loc[
        clean["event_name"] == "onboarding_step_completed",
        ["user_id", "event_timestamp_utc", "event_properties"],
    ].copy()
    onboarding_steps["step_number"] = onboarding_steps["event_properties"].map(
        lambda value: int(_property_value(value, "step_number"))
    )
    step_sequences = (
        onboarding_steps.sort_values("event_timestamp_utc")
        .groupby("user_id")["step_number"]
        .agg(list)
    )
    valid_prefixes = {(1,), (1, 2), (1, 2, 3)}
    assert all(tuple(sequence) in valid_prefixes for sequence in step_sequences), (
        "Invalid onboarding step order found"
    )
    started_users = set(
        clean.loc[clean["event_name"] == "onboarding_started", "user_id"]
    )
    assert set(step_sequences.index).issubset(started_users), (
        "Onboarding steps without onboarding_started found"
    )
    completed_users = set(
        clean.loc[clean["event_name"] == "onboarding_completed", "user_id"]
    )
    users_with_all_steps = {
        user_id
        for user_id, sequence in step_sequences.items()
        if tuple(sequence) == (1, 2, 3)
    }
    assert completed_users == users_with_all_steps, (
        "onboarding_completed does not match the required steps"
    )

    lesson_events = clean.loc[
        clean["event_name"].isin(["lesson_started", "lesson_completed"]),
        ["user_id", "session_id", "event_name", "event_timestamp_utc", "event_properties"],
    ].copy()
    lesson_events["lesson_id"] = lesson_events["event_properties"].map(
        lambda value: str(_property_value(value, "lesson_id"))
    )
    assert set(lesson_events["user_id"]).issubset(completed_users), (
        "Lesson events before onboarding completion found"
    )
    onboarding_completion_times = (
        clean.loc[clean["event_name"] == "onboarding_completed"]
        .groupby("user_id")["event_timestamp_utc"]
        .min()
    )
    assert (
        lesson_events["event_timestamp_utc"].to_numpy()
        >= onboarding_completion_times.reindex(lesson_events["user_id"]).to_numpy()
    ).all(), "Lesson events before onboarding completion found"
    starts = lesson_events.loc[lesson_events["event_name"] == "lesson_started"].set_index(
        ["user_id", "lesson_id"]
    )["event_timestamp_utc"]
    completions = lesson_events.loc[
        lesson_events["event_name"] == "lesson_completed"
    ].set_index(["user_id", "lesson_id"])["event_timestamp_utc"]
    assert completions.index.isin(starts.index).all(), (
        "lesson_completed without lesson_started found"
    )
    matching_starts = starts.reindex(completions.index)
    assert (completions.to_numpy() >= matching_starts.to_numpy()).all(), (
        "lesson_completed before lesson_started found"
    )

    paywalls = clean.loc[
        clean["event_name"] == "paywall_viewed",
        ["session_id", "event_timestamp_utc"],
    ]
    session_completions = (
        clean.loc[clean["event_name"] == "lesson_completed"]
        .groupby("session_id")["event_timestamp_utc"]
        .min()
    )
    assert paywalls["session_id"].isin(session_completions.index).all(), (
        "paywall_viewed without a completed lesson in the session"
    )
    assert (
        paywalls["event_timestamp_utc"].to_numpy()
        >= session_completions.reindex(paywalls["session_id"]).to_numpy()
    ).all(), "paywall_viewed before lesson completion found"

    distinct_events = int(events["event_id"].nunique())
    duplicate_extra_rows = int(len(events) - distinct_events)
    duplicate_rate = duplicate_extra_rows / distinct_events
    configured_duplicate_rate = float(
        config["events"]["raw_defects"]["duplicate_event_rate"]
    )
    if configured_duplicate_rate > 0:
        assert duplicate_extra_rows > 0, "Configured raw duplicates were not generated"
        assert abs(duplicate_rate - configured_duplicate_rate) <= 0.0001, (
            "Raw duplicate rate differs from configuration"
        )

    ingestion_lag = events["ingested_at_utc"] - events["event_timestamp_utc"]
    delayed_events = int((ingestion_lag >= pd.Timedelta(24, unit="h")).sum())

    return {
        "row_count": int(len(events)),
        "distinct_events": distinct_events,
        "duplicate_extra_rows": duplicate_extra_rows,
        "duplicate_rate": duplicate_rate,
        "user_count": int(events["user_id"].nunique()),
        "session_count": int(events["session_id"].nunique()),
        "delayed_events": delayed_events,
        "delayed_event_rate": delayed_events / len(events),
    }


def validate_events_file(
    events_path: Path, users_path: Path, config_path: Path
) -> list[str]:
    """Validate CSV files and return human-readable results."""
    events = load_events(events_path)
    users = load_users(users_path)
    config = load_config(config_path)
    profile = validate_events(events, users, config)
    return [
        f"PASS: event rows = {profile['row_count']:,}",
        f"PASS: distinct events = {profile['distinct_events']:,}",
        f"PASS: sessions = {profile['session_count']:,}",
        "PASS: event users, timestamps, dimensions, and sessions are valid",
        "PASS: onboarding, lesson, and paywall sequences are valid",
        (
            "EXPECTED RAW DEFECT: "
            f"{profile['duplicate_extra_rows']:,} duplicate rows "
            f"({profile['duplicate_rate']:.3%})"
        ),
        (
            "EXPECTED LATE ARRIVALS: "
            f"{profile['delayed_events']:,} rows "
            f"({profile['delayed_event_rate']:.3%})"
        ),
    ]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--events", type=Path, required=True)
    parser.add_argument("--users", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    for result in validate_events_file(args.events, args.users, args.config):
        print(result)


if __name__ == "__main__":
    main()
