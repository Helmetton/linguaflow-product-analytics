from copy import deepcopy
from pathlib import Path

import pandas as pd
import pytest

from src.generate_events import generate_events
from src.generate_experiment_assignments import generate_experiment_assignments
from src.generate_subscriptions import (
    SUBSCRIPTION_COLUMNS,
    generate_subscriptions,
    validate_subscriptions_config,
    write_subscriptions,
)
from src.generate_users import generate_users, load_config
from src.validate_subscriptions import load_subscriptions, validate_subscriptions


CONFIG_PATH = Path(__file__).parents[1] / "config" / "generator_config.yaml"


@pytest.fixture(scope="module")
def subscription_sample() -> tuple[
    dict, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame
]:
    config = load_config(CONFIG_PATH)
    config["generation"]["number_of_users"] = 4_000
    users = generate_users(config)
    events = generate_events(users, config)
    assignments = generate_experiment_assignments(events, users, config)
    subscriptions = generate_subscriptions(events, users, assignments, config)
    return config, users, events, assignments, subscriptions


def test_subscription_generation_is_reproducible(
    subscription_sample: tuple[
        dict, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame
    ],
) -> None:
    config, users, events, assignments, subscriptions = subscription_sample

    repeated = generate_subscriptions(events, users, assignments, config)

    pd.testing.assert_frame_equal(subscriptions, repeated)


def test_subscription_grain_and_contract(
    subscription_sample: tuple[
        dict, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame
    ],
) -> None:
    _, _, _, _, subscriptions = subscription_sample

    assert list(subscriptions.columns) == SUBSCRIPTION_COLUMNS
    assert subscriptions["subscription_event_id"].is_unique
    assert subscriptions["subscription_id"].nunique() < len(subscriptions)
    assert subscriptions["user_id"].nunique() == subscriptions[
        "subscription_id"
    ].nunique()


def test_subscription_validator_accepts_generated_data(
    subscription_sample: tuple[
        dict, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame
    ],
) -> None:
    config, users, events, assignments, subscriptions = subscription_sample

    profile = validate_subscriptions(
        subscriptions, events, users, assignments, config
    )

    assert profile["row_count"] == len(subscriptions)
    assert profile["subscription_count"] == subscriptions[
        "subscription_id"
    ].nunique()
    assert profile["gross_revenue_usd"] >= profile["net_revenue_usd"]


def test_financial_amount_and_refund_rules(
    subscription_sample: tuple[
        dict, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame
    ],
) -> None:
    _, _, _, _, subscriptions = subscription_sample
    financial = subscriptions["event_type"].isin(["charge", "renewal", "refund"])
    refunds = subscriptions["event_type"] == "refund"

    assert (subscriptions.loc[financial, "amount_usd"] > 0).all()
    assert subscriptions.loc[~financial, "amount_usd"].isna().all()
    assert subscriptions.loc[refunds, "related_charge_id"].notna().all()
    assert subscriptions.loc[~refunds, "related_charge_id"].isna().all()


def test_annual_plans_do_not_renew(
    subscription_sample: tuple[
        dict, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame
    ],
) -> None:
    _, _, _, _, subscriptions = subscription_sample

    annual_renewals = subscriptions.loc[
        (subscriptions["plan_type"] == "annual")
        & (subscriptions["event_type"] == "renewal")
    ]

    assert annual_renewals.empty


def test_subscription_events_respect_observation_end(
    subscription_sample: tuple[
        dict, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame
    ],
) -> None:
    config, _, _, _, subscriptions = subscription_sample
    end_exclusive = pd.Timestamp(
        config["subscriptions"]["observation_end_date"], tz="UTC"
    ) + pd.to_timedelta(1, unit="D")

    assert (subscriptions["event_timestamp_utc"] < end_exclusive).all()


def test_subscription_csv_round_trip(
    subscription_sample: tuple[
        dict, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame
    ],
    tmp_path: Path,
) -> None:
    _, _, _, _, subscriptions = subscription_sample
    output_path = tmp_path / "subscriptions.csv"

    write_subscriptions(subscriptions, output_path)
    loaded = load_subscriptions(output_path)

    assert output_path.exists()
    assert len(loaded) == len(subscriptions)
    assert loaded["subscription_event_id"].is_unique


def test_invalid_plan_probability_is_rejected() -> None:
    config = load_config(CONFIG_PATH)
    invalid = deepcopy(config)
    invalid["subscriptions"]["plan_probabilities"]["monthly"] = 0.90

    with pytest.raises(ValueError, match="sum to 1.0"):
        validate_subscriptions_config(invalid)
