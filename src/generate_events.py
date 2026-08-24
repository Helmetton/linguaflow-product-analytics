"""Generate synthetic LinguaFlow product events and sessions."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.generate_users import load_config


EVENT_COLUMNS = [
    "event_id",
    "event_timestamp_utc",
    "event_date",
    "ingested_at_utc",
    "user_id",
    "session_id",
    "event_name",
    "platform",
    "country",
    "app_version",
    "event_properties",
]

ONBOARDING_STEPS = (
    (1, "select_goal"),
    (2, "select_level"),
    (3, "daily_reminder"),
)

EVENT_NAMES = {
    "app_open",
    "onboarding_started",
    "onboarding_step_completed",
    "onboarding_completed",
    "lesson_started",
    "lesson_completed",
    "paywall_viewed",
    "app_crashed",
}


def load_users(path: Path) -> pd.DataFrame:
    """Load the users table using stable types for event generation."""
    users = pd.read_csv(
        path,
        dtype={
            "user_id": "string",
            "country": "string",
            "platform": "string",
            "device_model": "string",
            "os_version": "string",
            "app_version": "string",
            "acquisition_channel": "string",
            "campaign_id": "string",
            "language_selected": "string",
        },
    )
    users["install_timestamp_utc"] = pd.to_datetime(
        users["install_timestamp_utc"], utc=True
    )
    users["install_date"] = pd.to_datetime(users["install_date"]).dt.date
    return users


def _validate_probability(name: str, value: float) -> None:
    if not 0 <= value <= 1:
        raise ValueError(f"{name} must be between 0 and 1; got {value}")


def validate_events_config(config: dict[str, Any]) -> None:
    """Fail early when event-generation parameters are invalid."""
    events = config["events"]
    onboarding = events["onboarding"]
    activity = events["activity"]
    lessons = events["lessons"]
    paywall = events["paywall"]
    crashes = events["crashes"]
    ingestion = events["ingestion"]
    defects = events["raw_defects"]

    _validate_probability("onboarding.start_probability", onboarding["start_probability"])
    _validate_probability(
        "onboarding.first_lesson_probability",
        onboarding["first_lesson_probability"],
    )
    if len(onboarding["step_completion_probabilities"]) != len(ONBOARDING_STEPS):
        raise ValueError("One completion probability is required per onboarding step")
    for index, value in enumerate(onboarding["step_completion_probabilities"], start=1):
        _validate_probability(f"onboarding.step_{index}_probability", value)

    _validate_probability(
        "activity.day_1_base_probability", activity["day_1_base_probability"]
    )
    _validate_probability("activity.long_term_floor", activity["long_term_floor"])
    _validate_probability(
        "lessons.completion_probability", lessons["completion_probability"]
    )
    _validate_probability(
        "lessons.extra_lesson_probability", lessons["extra_lesson_probability"]
    )
    _validate_probability(
        "paywall.view_after_completed_lesson_probability",
        paywall["view_after_completed_lesson_probability"],
    )
    _validate_probability(
        "crashes.default_session_probability",
        crashes["default_session_probability"],
    )
    _validate_probability(
        "crashes.android_3_3_0_session_probability",
        crashes["android_3_3_0_session_probability"],
    )
    _validate_probability(
        "ingestion.delayed_event_probability",
        ingestion["delayed_event_probability"],
    )
    _validate_probability(
        "raw_defects.duplicate_event_rate", defects["duplicate_event_rate"]
    )

    if activity["max_days_after_install"] < 1:
        raise ValueError("activity.max_days_after_install must be positive")
    if activity["decay_rate"] < 0:
        raise ValueError("activity.decay_rate cannot be negative")
    if ingestion["typical_max_minutes"] < 0:
        raise ValueError("ingestion.typical_max_minutes cannot be negative")
    if ingestion["delayed_min_hours"] > ingestion["delayed_max_hours"]:
        raise ValueError("Delayed ingestion minimum cannot exceed its maximum")
    if pd.Timestamp(events["observation_end_date"]) < pd.Timestamp(
        config["generation"]["end_date"]
    ):
        raise ValueError("observation_end_date cannot precede the last install date")

    configured_channels = set(config["channels_by_platform"]["android"]) | set(
        config["channels_by_platform"]["ios"]
    )
    if set(activity["channel_multipliers"]) != configured_channels:
        raise ValueError("Activity multipliers must cover every acquisition channel")
    if set(activity["platform_multipliers"]) != set(config["platforms"]):
        raise ValueError("Activity multipliers must cover every platform")


def app_version_for_timestamp(timestamp: pd.Timestamp) -> str:
    """Return the app version active on an event date."""
    month_to_version = {
        1: "3.1.0",
        2: "3.1.0",
        3: "3.2.0",
        4: "3.3.0",
        5: "3.4.0",
        6: "3.4.1",
        7: "3.4.1",
    }
    return month_to_version[int(timestamp.month)]


def retention_probability(
    day_number: int,
    channel: str,
    platform: str,
    user_quality: float,
    activity_config: dict[str, Any],
) -> float:
    """Calculate a bounded probability of meaningful activity on day N."""
    base = float(activity_config["day_1_base_probability"])
    decay = float(activity_config["decay_rate"])
    floor = float(activity_config["long_term_floor"])
    time_component = base * np.exp(-decay * (day_number - 1)) + floor
    probability = (
        time_component
        * float(activity_config["channel_multipliers"][channel])
        * float(activity_config["platform_multipliers"][platform])
        * user_quality
    )
    return float(np.clip(probability, 0.01, 0.85))


def session_crash_probability(
    platform: str, app_version: str, crashes_config: dict[str, Any]
) -> float:
    """Return the configured session-level crash probability."""
    if platform == "android" and app_version == "3.3.0":
        return float(crashes_config["android_3_3_0_session_probability"])
    return float(crashes_config["default_session_probability"])


def _json_properties(properties: dict[str, Any]) -> str:
    return json.dumps(properties, sort_keys=True, separators=(",", ":"))


def _ingested_at(
    rng: np.random.Generator,
    event_timestamp: pd.Timestamp,
    ingestion_config: dict[str, Any],
) -> pd.Timestamp:
    if rng.random() < float(ingestion_config["delayed_event_probability"]):
        delay_seconds = rng.integers(
            int(ingestion_config["delayed_min_hours"]) * 3600,
            int(ingestion_config["delayed_max_hours"]) * 3600 + 1,
        )
    else:
        delay_seconds = rng.integers(
            0, int(ingestion_config["typical_max_minutes"]) * 60 + 1
        )
    return event_timestamp + pd.to_timedelta(int(delay_seconds), unit="s")


def generate_events(
    users: pd.DataFrame,
    config: dict[str, Any],
    include_raw_defects: bool = True,
) -> pd.DataFrame:
    """Generate deterministic events for the supplied users."""
    validate_events_config(config)
    events_config = config["events"]
    onboarding_config = events_config["onboarding"]
    activity_config = events_config["activity"]
    lessons_config = events_config["lessons"]
    paywall_config = events_config["paywall"]
    crashes_config = events_config["crashes"]
    ingestion_config = events_config["ingestion"]
    rng = np.random.default_rng(int(config["generation"]["seed"]) + 1)

    normalized_users = users.copy()
    normalized_users["install_timestamp_utc"] = pd.to_datetime(
        normalized_users["install_timestamp_utc"], utc=True
    )
    normalized_users = normalized_users.sort_values("user_id")
    observation_end = pd.Timestamp(events_config["observation_end_date"], tz="UTC")

    records: list[tuple[Any, ...]] = []

    def add_event(
        timestamp: pd.Timestamp,
        user_id: str,
        session_id: str,
        event_name: str,
        platform: str,
        country: str,
        app_version: str,
        properties: dict[str, Any],
    ) -> None:
        records.append(
            (
                timestamp,
                timestamp.date(),
                _ingested_at(rng, timestamp, ingestion_config),
                user_id,
                session_id,
                event_name,
                platform,
                country,
                app_version,
                _json_properties(properties),
            )
        )

    for user in normalized_users.itertuples(index=False):
        user_id = str(user.user_id)
        platform = str(user.platform)
        country = str(user.country)
        channel = str(user.acquisition_channel)
        install_timestamp = pd.Timestamp(user.install_timestamp_utc)
        user_token = user_id.removeprefix("usr_")
        lesson_sequence = 0
        user_quality = float(0.60 + 0.80 * rng.beta(2.2, 2.0))

        session_id = f"ses_{user_token}_00"
        current_timestamp = install_timestamp + pd.Timedelta(1, unit="m")
        initial_version = str(user.app_version)
        add_event(
            current_timestamp,
            user_id,
            session_id,
            "app_open",
            platform,
            country,
            initial_version,
            {"open_source": "install"},
        )

        onboarding_completed = False
        completed_lesson_in_session = False
        if rng.random() < float(onboarding_config["start_probability"]):
            current_timestamp += pd.Timedelta(1, unit="m")
            add_event(
                current_timestamp,
                user_id,
                session_id,
                "onboarding_started",
                platform,
                country,
                initial_version,
                {"flow_version": "v1"},
            )

            completed_steps = 0
            for (step_number, step_name), probability in zip(
                ONBOARDING_STEPS,
                onboarding_config["step_completion_probabilities"],
                strict=True,
            ):
                if rng.random() >= float(probability):
                    break
                current_timestamp += pd.Timedelta(1, unit="m")
                completed_steps += 1
                add_event(
                    current_timestamp,
                    user_id,
                    session_id,
                    "onboarding_step_completed",
                    platform,
                    country,
                    initial_version,
                    {
                        "flow_version": "v1",
                        "step_name": step_name,
                        "step_number": step_number,
                    },
                )

            onboarding_completed = completed_steps == len(ONBOARDING_STEPS)
            if onboarding_completed:
                current_timestamp += pd.Timedelta(1, unit="m")
                add_event(
                    current_timestamp,
                    user_id,
                    session_id,
                    "onboarding_completed",
                    platform,
                    country,
                    initial_version,
                    {"flow_version": "v1"},
                )

                if rng.random() < float(
                    onboarding_config["first_lesson_probability"]
                ):
                    lesson_sequence += 1
                    lesson_id = f"les_{user_token}_{lesson_sequence:03d}"
                    current_timestamp += pd.Timedelta(1, unit="m")
                    add_event(
                        current_timestamp,
                        user_id,
                        session_id,
                        "lesson_started",
                        platform,
                        country,
                        initial_version,
                        {
                            "difficulty": "beginner",
                            "lesson_id": lesson_id,
                            "lesson_sequence": lesson_sequence,
                        },
                    )
                    if rng.random() < float(
                        lessons_config["completion_probability"]
                    ):
                        duration_seconds = int(rng.integers(240, 901))
                        current_timestamp += pd.Timedelta(
                            duration_seconds, unit="s"
                        )
                        completed_lesson_in_session = True
                        add_event(
                            current_timestamp,
                            user_id,
                            session_id,
                            "lesson_completed",
                            platform,
                            country,
                            initial_version,
                            {
                                "difficulty": "beginner",
                                "duration_seconds": duration_seconds,
                                "lesson_id": lesson_id,
                                "lesson_sequence": lesson_sequence,
                            },
                        )

        if completed_lesson_in_session and rng.random() < float(
            paywall_config["view_after_completed_lesson_probability"]
        ):
            current_timestamp += pd.Timedelta(30, unit="s")
            add_event(
                current_timestamp,
                user_id,
                session_id,
                "paywall_viewed",
                platform,
                country,
                initial_version,
                {"paywall_id": "standard_v1", "trigger": "lesson_completed"},
            )

        if rng.random() < session_crash_probability(
            platform, initial_version, crashes_config
        ):
            current_timestamp += pd.Timedelta(15, unit="s")
            add_event(
                current_timestamp,
                user_id,
                session_id,
                "app_crashed",
                platform,
                country,
                initial_version,
                {"crash_type": "unexpected_termination", "screen_name": "home"},
            )

        if not onboarding_completed:
            continue

        install_day = install_timestamp.normalize()
        max_days = int(activity_config["max_days_after_install"])
        for day_number in range(1, max_days + 1):
            active_day = install_day + pd.Timedelta(day_number, unit="D")
            if active_day > observation_end:
                break
            probability = retention_probability(
                day_number, channel, platform, user_quality, activity_config
            )
            if rng.random() >= probability:
                continue

            session_id = f"ses_{user_token}_{day_number:02d}"
            seconds_into_day = int(rng.integers(8 * 3600, 22 * 3600))
            current_timestamp = active_day + pd.Timedelta(
                seconds_into_day, unit="s"
            )
            current_version = app_version_for_timestamp(current_timestamp)
            add_event(
                current_timestamp,
                user_id,
                session_id,
                "app_open",
                platform,
                country,
                current_version,
                {"open_source": "return_visit"},
            )

            lesson_count = 1
            if rng.random() < float(lessons_config["extra_lesson_probability"]):
                lesson_count += 1
            if rng.random() < float(lessons_config["extra_lesson_probability"]) * 0.35:
                lesson_count += 1

            completed_lesson_in_session = False
            for _ in range(lesson_count):
                lesson_sequence += 1
                lesson_id = f"les_{user_token}_{lesson_sequence:03d}"
                difficulty = (
                    "beginner" if lesson_sequence <= 5 else "intermediate"
                )
                current_timestamp += pd.Timedelta(
                    int(rng.integers(30, 181)), unit="s"
                )
                add_event(
                    current_timestamp,
                    user_id,
                    session_id,
                    "lesson_started",
                    platform,
                    country,
                    current_version,
                    {
                        "difficulty": difficulty,
                        "lesson_id": lesson_id,
                        "lesson_sequence": lesson_sequence,
                    },
                )
                if rng.random() < float(lessons_config["completion_probability"]):
                    duration_seconds = int(rng.integers(240, 901))
                    current_timestamp += pd.Timedelta(duration_seconds, unit="s")
                    completed_lesson_in_session = True
                    add_event(
                        current_timestamp,
                        user_id,
                        session_id,
                        "lesson_completed",
                        platform,
                        country,
                        current_version,
                        {
                            "difficulty": difficulty,
                            "duration_seconds": duration_seconds,
                            "lesson_id": lesson_id,
                            "lesson_sequence": lesson_sequence,
                        },
                    )

            if completed_lesson_in_session and rng.random() < float(
                paywall_config["view_after_completed_lesson_probability"]
            ):
                current_timestamp += pd.Timedelta(30, unit="s")
                add_event(
                    current_timestamp,
                    user_id,
                    session_id,
                    "paywall_viewed",
                    platform,
                    country,
                    current_version,
                    {
                        "paywall_id": "standard_v1",
                        "trigger": "lesson_completed",
                    },
                )

            if rng.random() < session_crash_probability(
                platform, current_version, crashes_config
            ):
                current_timestamp += pd.Timedelta(15, unit="s")
                add_event(
                    current_timestamp,
                    user_id,
                    session_id,
                    "app_crashed",
                    platform,
                    country,
                    current_version,
                    {
                        "crash_type": "unexpected_termination",
                        "screen_name": "lesson",
                    },
                )

    events = pd.DataFrame(
        records,
        columns=[
            "event_timestamp_utc",
            "event_date",
            "ingested_at_utc",
            "user_id",
            "session_id",
            "event_name",
            "platform",
            "country",
            "app_version",
            "event_properties",
        ],
    ).sort_values(
        ["event_timestamp_utc", "user_id", "session_id"], kind="mergesort"
    )
    events.insert(
        0,
        "event_id",
        [f"evt_{index:010d}" for index in range(1, len(events) + 1)],
    )

    if include_raw_defects:
        duplicate_rate = float(
            events_config["raw_defects"]["duplicate_event_rate"]
        )
        duplicate_count = int(round(len(events) * duplicate_rate))
        if duplicate_count:
            duplicates = events.sample(
                n=duplicate_count,
                random_state=int(config["generation"]["seed"]) + 2,
            )
            events = pd.concat([events, duplicates], ignore_index=True)
            events = events.sort_values(
                ["event_timestamp_utc", "event_id"], kind="mergesort"
            ).reset_index(drop=True)

    return events[EVENT_COLUMNS]


def write_events(events: pd.DataFrame, output_path: Path) -> None:
    """Write events to CSV and create the output directory when needed."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    events.to_csv(output_path, index=False, date_format="%Y-%m-%dT%H:%M:%SZ")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--users", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--clean",
        action="store_true",
        help="Skip intentional raw duplicate injection.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = load_config(args.config)
    users = load_users(args.users)
    events = generate_events(users, config, include_raw_defects=not args.clean)
    write_events(events, args.output)
    duplicate_rows = int(events.duplicated("event_id", keep=False).sum())

    print(f"Generated {len(events):,} event rows")
    print(f"Distinct events: {events['event_id'].nunique():,}")
    print(f"Sessions: {events['session_id'].nunique():,}")
    print(f"Rows participating in duplicate event IDs: {duplicate_rows:,}")
    print(f"Event range: {events['event_date'].min()} to {events['event_date'].max()}")
    print(f"Output: {args.output}")


if __name__ == "__main__":
    main()
