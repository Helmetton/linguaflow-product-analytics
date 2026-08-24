from copy import deepcopy
from pathlib import Path

import pandas as pd
import pytest

from src.generate_campaigns import generate_campaigns
from src.generate_marketing_spend import (
    MARKETING_SPEND_COLUMNS,
    generate_marketing_spend,
    write_marketing_spend,
)
from src.generate_users import generate_users, load_config, validate_config
from src.validate_marketing_spend import (
    load_marketing_spend,
    validate_marketing_spend,
)


CONFIG_PATH = Path(__file__).parents[1] / "config" / "generator_config.yaml"


@pytest.fixture
def config() -> dict:
    result = load_config(CONFIG_PATH)
    result["generation"]["number_of_users"] = 2_000
    return result


@pytest.fixture
def generated_tables(config: dict) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    users = generate_users(config)
    campaigns = generate_campaigns(config)
    marketing_spend = generate_marketing_spend(users, campaigns, config)
    return users, campaigns, marketing_spend


def test_marketing_spend_is_reproducible(config: dict) -> None:
    users = generate_users(config)
    campaigns = generate_campaigns(config)

    first = generate_marketing_spend(users, campaigns, config)
    second = generate_marketing_spend(users, campaigns, config)

    pd.testing.assert_frame_equal(first, second)


def test_marketing_spend_grain_and_contract(
    generated_tables: tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame],
) -> None:
    _, _, marketing_spend = generated_tables

    assert list(marketing_spend.columns) == MARKETING_SPEND_COLUMNS
    assert len(marketing_spend) == 6_335
    assert marketing_spend["spend_id"].is_unique
    assert not marketing_spend.duplicated(["spend_date", "campaign_id"]).any()


def test_marketing_spend_reconciles_with_users(
    generated_tables: tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame],
    config: dict,
) -> None:
    users, campaigns, marketing_spend = generated_tables

    profile = validate_marketing_spend(marketing_spend, campaigns, users, config)

    assert profile["row_count"] == 6_335
    assert profile["attributed_installs"] == users["campaign_id"].notna().sum()


def test_zero_install_days_are_retained(
    generated_tables: tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame],
) -> None:
    _, _, marketing_spend = generated_tables
    zero_install_days = marketing_spend["installs"] == 0

    assert zero_install_days.any()
    assert (marketing_spend.loc[zero_install_days, "spend_usd"] > 0).all()


def test_marketing_funnel_counts_are_logical(
    generated_tables: tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame],
) -> None:
    _, _, marketing_spend = generated_tables

    assert (marketing_spend["installs"] <= marketing_spend["clicks"]).all()
    assert (marketing_spend["clicks"] <= marketing_spend["impressions"]).all()
    assert (marketing_spend["spend_usd"] > 0).all()


def test_marketing_spend_csv_round_trip(
    generated_tables: tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame],
    tmp_path: Path,
) -> None:
    _, _, marketing_spend = generated_tables
    output_path = tmp_path / "marketing_spend.csv"

    write_marketing_spend(marketing_spend, output_path)
    loaded = load_marketing_spend(output_path)

    assert output_path.exists()
    assert len(loaded) == len(marketing_spend)
    assert loaded["spend_id"].is_unique


def test_missing_channel_assumption_is_rejected(config: dict) -> None:
    invalid = deepcopy(config)
    del invalid["marketing_spend"]["channel_assumptions"]["tiktok"]

    with pytest.raises(ValueError, match="cover every paid channel"):
        validate_config(invalid)
