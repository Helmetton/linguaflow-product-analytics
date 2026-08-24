from copy import deepcopy
from pathlib import Path

import pandas as pd
import pytest

from src.generate_events import generate_events
from src.generate_experiment_assignments import (
    ASSIGNMENT_COLUMNS,
    eligible_paywall_exposures,
    generate_experiment_assignments,
    validate_experiment_config,
    write_experiment_assignments,
)
from src.generate_users import generate_users, load_config
from src.validate_experiment_assignments import (
    load_experiment_assignments,
    validate_experiment_assignments,
)


CONFIG_PATH = Path(__file__).parents[1] / "config" / "generator_config.yaml"


@pytest.fixture(scope="module")
def experiment_sample() -> tuple[dict, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    config = load_config(CONFIG_PATH)
    config["generation"]["number_of_users"] = 3_000
    users = generate_users(config)
    events = generate_events(users, config)
    assignments = generate_experiment_assignments(events, users, config)
    return config, users, events, assignments


def test_assignment_generation_is_reproducible(
    experiment_sample: tuple[dict, pd.DataFrame, pd.DataFrame, pd.DataFrame],
) -> None:
    config, users, events, assignments = experiment_sample

    repeated = generate_experiment_assignments(events, users, config)

    pd.testing.assert_frame_equal(assignments, repeated)


def test_assignment_grain_and_eligibility(
    experiment_sample: tuple[dict, pd.DataFrame, pd.DataFrame, pd.DataFrame],
) -> None:
    config, _, events, assignments = experiment_sample
    eligible = eligible_paywall_exposures(events, config)

    assert list(assignments.columns) == ASSIGNMENT_COLUMNS
    assert len(assignments) == len(eligible)
    assert not assignments.duplicated(["experiment_id", "user_id"]).any()
    assert set(assignments["user_id"]) == set(eligible["user_id"])


def test_assignment_validator_accepts_generated_data(
    experiment_sample: tuple[dict, pd.DataFrame, pd.DataFrame, pd.DataFrame],
) -> None:
    config, users, events, assignments = experiment_sample

    profile = validate_experiment_assignments(
        assignments, events, users, config
    )

    assert profile["assignment_count"] == len(assignments)
    assert profile["control_count"] + profile["treatment_count"] == len(assignments)


def test_assignment_precedes_exposure_by_configured_lead(
    experiment_sample: tuple[dict, pd.DataFrame, pd.DataFrame, pd.DataFrame],
) -> None:
    config, _, events, assignments = experiment_sample
    exposures = eligible_paywall_exposures(events, config).set_index("user_id")
    lead = pd.to_timedelta(
        config["experiment"]["assignment_lead_seconds"], unit="s"
    )
    expected = assignments["user_id"].map(exposures["event_timestamp_utc"]) - lead

    assert (assignments["assigned_at_utc"] == expected).all()


def test_assignment_csv_round_trip(
    experiment_sample: tuple[dict, pd.DataFrame, pd.DataFrame, pd.DataFrame],
    tmp_path: Path,
) -> None:
    _, _, _, assignments = experiment_sample
    output_path = tmp_path / "experiment_assignments.csv"

    write_experiment_assignments(assignments, output_path)
    loaded = load_experiment_assignments(output_path)

    assert output_path.exists()
    assert len(loaded) == len(assignments)
    assert set(loaded["variant"]) == {"control", "treatment"}


def test_invalid_variant_probability_is_rejected() -> None:
    config = load_config(CONFIG_PATH)
    invalid = deepcopy(config)
    invalid["experiment"]["variants"]["control"] = 0.75

    with pytest.raises(ValueError, match="sum to 1.0"):
        validate_experiment_config(invalid)
