from argparse import Namespace
from copy import deepcopy
from pathlib import Path
import warnings

import pandas as pd
import pytest

import src.generate_events as events_module
from src.generate_events import (
    EVENT_COLUMNS,
    EVENT_NAMES,
    generate_events,
    retention_probability,
    session_crash_probability,
    validate_events_config,
)
from src.generate_users import generate_users, load_config
from src.validate_events import validate_events


CONFIG_PATH = Path(__file__).parents[1] / "config" / "generator_config.yaml"


@pytest.fixture(scope="module")
def event_sample() -> tuple[dict, pd.DataFrame, pd.DataFrame]:
    config = load_config(CONFIG_PATH)
    config["generation"]["number_of_users"] = 3_000
    users = generate_users(config)
    events = generate_events(users, config)
    return config, users, events


def test_event_generation_is_reproducible() -> None:
    config = load_config(CONFIG_PATH)
    config["generation"]["number_of_users"] = 250
    users = generate_users(config)

    first = generate_events(users, config)
    second = generate_events(users, config)

    pd.testing.assert_frame_equal(first, second)


def test_schema_event_names_and_intentional_duplicates(
    event_sample: tuple[dict, pd.DataFrame, pd.DataFrame],
) -> None:
    config, _, events = event_sample

    assert list(events.columns) == EVENT_COLUMNS
    assert set(events["event_name"]).issubset(EVENT_NAMES)
    assert events["event_id"].notna().all()
    assert events["event_id"].duplicated().any()

    duplicate_rate = (len(events) - events["event_id"].nunique()) / events[
        "event_id"
    ].nunique()
    assert duplicate_rate == pytest.approx(
        config["events"]["raw_defects"]["duplicate_event_rate"], abs=0.0001
    )


def test_contract_validator_accepts_generated_raw_events(
    event_sample: tuple[dict, pd.DataFrame, pd.DataFrame],
) -> None:
    config, users, events = event_sample

    profile = validate_events(events, users, config)

    assert profile["row_count"] == len(events)
    assert profile["distinct_events"] == events["event_id"].nunique()
    assert profile["user_count"] == len(users)
    assert profile["delayed_events"] > 0


def test_clean_generation_has_unique_event_ids(
    event_sample: tuple[dict, pd.DataFrame, pd.DataFrame],
) -> None:
    config, users, _ = event_sample
    clean = generate_events(users.head(300), config, include_raw_defects=False)

    assert clean["event_id"].is_unique


def test_tiktok_has_lower_return_probability_than_apple_search_ads() -> None:
    config = load_config(CONFIG_PATH)
    activity = config["events"]["activity"]

    tiktok = retention_probability(7, "tiktok", "ios", 1.0, activity)
    apple_ads = retention_probability(
        7, "apple_search_ads", "ios", 1.0, activity
    )

    assert tiktok < apple_ads


def test_android_3_3_0_has_elevated_crash_probability() -> None:
    config = load_config(CONFIG_PATH)
    crashes = config["events"]["crashes"]

    affected = session_crash_probability("android", "3.3.0", crashes)
    baseline = session_crash_probability("android", "3.4.0", crashes)

    assert affected > baseline


def test_invalid_event_probability_is_rejected() -> None:
    config = load_config(CONFIG_PATH)
    invalid = deepcopy(config)
    invalid["events"]["raw_defects"]["duplicate_event_rate"] = 1.5

    with pytest.raises(ValueError, match="between 0 and 1"):
        validate_events_config(invalid)


def test_cli_writes_generated_events(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config = load_config(CONFIG_PATH)
    config["generation"]["number_of_users"] = 25
    users = generate_users(config)
    output_path = tmp_path / "events.csv"

    monkeypatch.setattr(
        events_module,
        "parse_args",
        lambda: Namespace(
            users=tmp_path / "users.csv",
            config=CONFIG_PATH,
            output=output_path,
            clean=False,
        ),
    )
    monkeypatch.setattr(events_module, "load_config", lambda _: config)
    monkeypatch.setattr(events_module, "load_users", lambda _: users)

    events_module.main()

    assert output_path.exists()
    written_events = pd.read_csv(output_path)
    assert not written_events.empty
    assert list(written_events.columns) == EVENT_COLUMNS


def test_event_generation_emits_no_deprecation_warnings() -> None:
    config = load_config(CONFIG_PATH)
    config["generation"]["number_of_users"] = 25
    users = generate_users(config)

    with warnings.catch_warnings():
        warnings.simplefilter("error", DeprecationWarning)
        generate_events(users, config)
