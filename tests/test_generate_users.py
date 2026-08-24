from copy import deepcopy
from pathlib import Path

import pandas as pd
import pytest

from src.generate_users import generate_users, load_config, validate_config


CONFIG_PATH = Path(__file__).parents[1] / "config" / "generator_config.yaml"


@pytest.fixture
def small_config() -> dict:
    config = load_config(CONFIG_PATH)
    config["generation"]["number_of_users"] = 2_000
    return config


def test_generation_is_reproducible(small_config: dict) -> None:
    first = generate_users(small_config)
    second = generate_users(small_config)
    pd.testing.assert_frame_equal(first, second)


def test_user_grain_and_required_fields(small_config: dict) -> None:
    users = generate_users(small_config)

    assert len(users) == 2_000
    assert users["user_id"].is_unique
    assert not users["user_id"].isna().any()
    assert not users["install_timestamp_utc"].isna().any()


def test_install_dates_match_timestamps_and_config(small_config: dict) -> None:
    users = generate_users(small_config)

    assert (
        users["install_date"]
        == users["install_timestamp_utc"].dt.date
    ).all()
    assert users["install_date"].min() >= pd.Timestamp("2026-01-01").date()
    assert users["install_date"].max() <= pd.Timestamp("2026-06-30").date()


def test_channel_platform_and_campaign_rules(small_config: dict) -> None:
    users = generate_users(small_config)
    organic = users["acquisition_channel"] == "organic"
    apple_ads = users["acquisition_channel"] == "apple_search_ads"

    assert users.loc[organic, "campaign_id"].isna().all()
    assert users.loc[~organic, "campaign_id"].notna().all()
    assert (users.loc[apple_ads, "platform"] == "ios").all()

    campaign_map = (
        users.loc[
            ~organic,
            ["campaign_id", "acquisition_channel", "country", "platform"],
        ]
        .drop_duplicates()
    )
    assert campaign_map["campaign_id"].is_unique


def test_allowed_categories(small_config: dict) -> None:
    users = generate_users(small_config)

    assert set(users["country"]).issubset(small_config["countries"])
    assert set(users["platform"]).issubset(small_config["platforms"])
    assert set(users["language_selected"]).issubset(small_config["languages"])


def test_invalid_probability_map_is_rejected(small_config: dict) -> None:
    invalid = deepcopy(small_config)
    invalid["platforms"]["android"] = 0.9

    with pytest.raises(ValueError, match="must sum to 1.0"):
        validate_config(invalid)
