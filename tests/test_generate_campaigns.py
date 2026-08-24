from copy import deepcopy
from pathlib import Path

import pandas as pd
import pytest

from src.generate_campaigns import (
    CAMPAIGN_COLUMNS,
    generate_campaigns,
    write_campaigns,
)
from src.generate_users import generate_users, load_config, validate_config
from src.validate_campaigns import load_campaigns, validate_campaigns


CONFIG_PATH = Path(__file__).parents[1] / "config" / "generator_config.yaml"


@pytest.fixture
def config() -> dict:
    result = load_config(CONFIG_PATH)
    result["generation"]["number_of_users"] = 2_000
    return result


def test_campaign_generation_is_reproducible(config: dict) -> None:
    first = generate_campaigns(config)
    second = generate_campaigns(config)

    pd.testing.assert_frame_equal(first, second)


def test_campaign_grain_and_contract(config: dict) -> None:
    campaigns = generate_campaigns(config)

    assert list(campaigns.columns) == CAMPAIGN_COLUMNS
    assert len(campaigns) == 105
    assert campaigns["campaign_id"].is_unique
    assert (campaigns["acquisition_channel"] != "organic").all()
    assert (
        campaigns.loc[
            campaigns["acquisition_channel"] == "apple_search_ads",
            "platform",
        ]
        == "ios"
    ).all()


def test_paid_users_reference_active_campaigns(config: dict) -> None:
    campaigns = generate_campaigns(config)
    users = generate_users(config)

    profile = validate_campaigns(campaigns, users, config)

    assert profile["campaign_count"] == 105
    assert profile["paid_user_count"] > 0


def test_campaign_csv_round_trip(config: dict, tmp_path: Path) -> None:
    campaigns = generate_campaigns(config)
    output_path = tmp_path / "campaigns.csv"

    write_campaigns(campaigns, output_path)
    loaded = load_campaigns(output_path)

    assert output_path.exists()
    assert len(loaded) == len(campaigns)
    assert loaded["campaign_id"].is_unique


def test_campaign_period_gap_is_rejected(config: dict) -> None:
    invalid = deepcopy(config)
    invalid["campaigns"]["periods"][1]["start_date"] = "2026-03-02"

    with pytest.raises(ValueError, match="cover every generation date"):
        validate_config(invalid)


def test_campaign_period_overlap_is_rejected(config: dict) -> None:
    invalid = deepcopy(config)
    invalid["campaigns"]["periods"][1]["start_date"] = "2026-02-28"

    with pytest.raises(ValueError, match="cover every generation date"):
        validate_config(invalid)
