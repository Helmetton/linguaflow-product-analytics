"""Generate the synthetic LinguaFlow user acquisition table."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml


IOS_DEVICES = np.array(
    ["iPhone 12", "iPhone 13", "iPhone 14", "iPhone 15", "iPhone SE"]
)
ANDROID_DEVICES = np.array(
    [
        "Samsung Galaxy A54",
        "Samsung Galaxy S23",
        "Google Pixel 7",
        "Google Pixel 8",
        "Xiaomi Redmi Note 13",
    ]
)
IOS_VERSIONS = np.array(["iOS 16.7", "iOS 17.3", "iOS 17.6", "iOS 18.0"])
ANDROID_VERSIONS = np.array(
    ["Android 12", "Android 13", "Android 14", "Android 15"]
)


def load_config(path: Path) -> dict[str, Any]:
    """Load a YAML generator configuration."""
    with path.open("r", encoding="utf-8") as file:
        return yaml.safe_load(file)


def _validate_probability_map(name: str, values: dict[str, float]) -> None:
    total = sum(values.values())
    if not np.isclose(total, 1.0):
        raise ValueError(f"Probabilities in {name} must sum to 1.0; got {total}")
    if any(value < 0 for value in values.values()):
        raise ValueError(f"Probabilities in {name} cannot be negative")


def validate_config(config: dict[str, Any]) -> None:
    """Fail early when the configuration cannot produce valid users."""
    generation = config["generation"]
    if generation["number_of_users"] <= 0:
        raise ValueError("number_of_users must be positive")
    if pd.Timestamp(generation["start_date"]) > pd.Timestamp(generation["end_date"]):
        raise ValueError("start_date must not be after end_date")

    _validate_probability_map("countries", config["countries"])
    _validate_probability_map("platforms", config["platforms"])
    _validate_probability_map("languages", config["languages"])
    for platform, channels in config["channels_by_platform"].items():
        _validate_probability_map(f"channels_by_platform.{platform}", channels)

    campaign_periods = config["campaigns"]["periods"]
    if not campaign_periods:
        raise ValueError("At least one campaign period is required")
    campaign_numbers = [
        int(period["campaign_number"]) for period in campaign_periods
    ]
    if len(campaign_numbers) != len(set(campaign_numbers)):
        raise ValueError("Campaign numbers must be unique")

    generation_dates = pd.date_range(
        generation["start_date"], generation["end_date"], freq="D"
    )
    coverage = pd.Series(0, index=generation_dates, dtype="int64")
    for period in campaign_periods:
        start_date = pd.Timestamp(period["start_date"])
        end_date = pd.Timestamp(period["end_date"])
        if start_date > end_date:
            raise ValueError("Campaign start_date must not be after end_date")
        coverage.loc[(coverage.index >= start_date) & (coverage.index <= end_date)] += 1
    if not (coverage == 1).all():
        raise ValueError(
            "Campaign periods must cover every generation date exactly once"
        )

    spend_config = config["marketing_spend"]
    if float(spend_config["daily_cpi_variation"]) < 0:
        raise ValueError("daily_cpi_variation cannot be negative")
    if float(spend_config["zero_install_spend_fraction"]) <= 0:
        raise ValueError("zero_install_spend_fraction must be positive")

    paid_channels = {
        channel
        for channels in config["channels_by_platform"].values()
        for channel in channels
        if channel != "organic"
    }
    assumptions = spend_config["channel_assumptions"]
    if set(assumptions) != paid_channels:
        raise ValueError(
            "Marketing-spend assumptions must cover every paid channel exactly"
        )
    for channel, values in assumptions.items():
        if float(values["target_cpi_usd"]) <= 0:
            raise ValueError(f"target_cpi_usd must be positive for {channel}")
        if float(values["target_cpc_usd"]) <= 0:
            raise ValueError(f"target_cpc_usd must be positive for {channel}")
        target_ctr = float(values["target_ctr"])
        if not 0 < target_ctr <= 1:
            raise ValueError(f"target_ctr must be between 0 and 1 for {channel}")


def _weighted_choice(
    rng: np.random.Generator, values: dict[str, float], size: int
) -> np.ndarray:
    labels = np.array(list(values.keys()))
    probabilities = np.array(list(values.values()), dtype=float)
    return rng.choice(labels, size=size, p=probabilities)


def _generate_install_timestamps(
    rng: np.random.Generator, start_date: str, end_date: str, size: int
) -> pd.DatetimeIndex:
    start = pd.Timestamp(start_date, tz="UTC")
    end_exclusive = pd.Timestamp(end_date, tz="UTC") + pd.offsets.Day(1)
    total_seconds = int((end_exclusive - start).total_seconds())
    offsets = rng.integers(0, total_seconds, size=size)
    return pd.DatetimeIndex(start + pd.to_timedelta(offsets, unit="s"))


def _choose_channels(
    rng: np.random.Generator,
    platforms: np.ndarray,
    channels_by_platform: dict[str, dict[str, float]],
) -> np.ndarray:
    channels = np.empty(len(platforms), dtype=object)
    for platform in np.unique(platforms):
        mask = platforms == platform
        channels[mask] = _weighted_choice(
            rng, channels_by_platform[platform], int(mask.sum())
        )
    return channels.astype(str)


def _choose_device_attribute(
    rng: np.random.Generator,
    platforms: np.ndarray,
    ios_values: np.ndarray,
    android_values: np.ndarray,
) -> np.ndarray:
    result = np.empty(len(platforms), dtype=object)
    ios_mask = platforms == "ios"
    result[ios_mask] = rng.choice(ios_values, size=int(ios_mask.sum()))
    result[~ios_mask] = rng.choice(android_values, size=int((~ios_mask).sum()))
    return result.astype(str)


def _app_version_for_date(install_dates: pd.Series) -> np.ndarray:
    month_to_version = {
        1: "3.1.0",
        2: "3.1.0",
        3: "3.2.0",
        4: "3.3.0",
        5: "3.4.0",
        6: "3.4.1",
    }
    months = pd.to_datetime(install_dates).dt.month
    return months.map(month_to_version).to_numpy()


def _campaign_number_for_dates(
    install_dates: pd.Series, campaign_periods: list[dict[str, Any]]
) -> np.ndarray:
    """Map every installation date to its configured campaign period."""
    normalized_dates = pd.to_datetime(install_dates)
    campaign_numbers = np.full(len(normalized_dates), -1, dtype=int)
    for period in campaign_periods:
        start_date = pd.Timestamp(period["start_date"])
        end_date = pd.Timestamp(period["end_date"])
        mask = normalized_dates.between(start_date, end_date)
        campaign_numbers[mask] = int(period["campaign_number"])
    if (campaign_numbers < 0).any():
        raise ValueError("An installation date has no active campaign period")
    return campaign_numbers


def generate_users(config: dict[str, Any]) -> pd.DataFrame:
    """Generate one deterministic row per synthetic installed user."""
    validate_config(config)
    generation = config["generation"]
    size = int(generation["number_of_users"])
    rng = np.random.default_rng(int(generation["seed"]))

    timestamps = _generate_install_timestamps(
        rng, generation["start_date"], generation["end_date"], size
    )
    platforms = _weighted_choice(rng, config["platforms"], size)
    countries = _weighted_choice(rng, config["countries"], size)
    channels = _choose_channels(rng, platforms, config["channels_by_platform"])
    languages = _weighted_choice(rng, config["languages"], size)

    install_dates = pd.Series(timestamps.date)
    devices = _choose_device_attribute(
        rng, platforms, IOS_DEVICES, ANDROID_DEVICES
    )
    os_versions = _choose_device_attribute(
        rng, platforms, IOS_VERSIONS, ANDROID_VERSIONS
    )

    campaign_numbers = _campaign_number_for_dates(
        install_dates, config["campaigns"]["periods"]
    )
    campaign_ids = np.array(
        [
            None
            if channel == "organic"
            else f"{channel}_{country.lower()}_{platform}_{number:02d}"
            for channel, country, platform, number in zip(
                channels,
                countries,
                platforms,
                campaign_numbers,
                strict=True,
            )
        ],
        dtype=object,
    )

    users = pd.DataFrame(
        {
            "user_id": [f"usr_{index:07d}" for index in range(1, size + 1)],
            "install_timestamp_utc": timestamps,
            "install_date": install_dates,
            "country": countries,
            "platform": platforms,
            "device_model": devices,
            "os_version": os_versions,
            "app_version": _app_version_for_date(install_dates),
            "acquisition_channel": channels,
            "campaign_id": campaign_ids,
            "language_selected": languages,
        }
    )

    return users.sort_values("install_timestamp_utc").reset_index(drop=True)


def write_users(users: pd.DataFrame, output_path: Path) -> None:
    """Write generated users to CSV, creating the parent directory if needed."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    users.to_csv(output_path, index=False, date_format="%Y-%m-%dT%H:%M:%SZ")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = load_config(args.config)
    users = generate_users(config)
    write_users(users, args.output)

    print(f"Generated {len(users):,} users")
    print(f"Date range: {users['install_date'].min()} to {users['install_date'].max()}")
    print(f"Output: {args.output}")


if __name__ == "__main__":
    main()
