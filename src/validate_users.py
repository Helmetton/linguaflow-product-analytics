"""Validate a generated LinguaFlow users CSV against its data contract."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from src.generate_users import load_config


def validate_users_file(users_path: Path, config_path: Path) -> list[str]:
    """Return human-readable validation results or raise AssertionError."""
    config = load_config(config_path)
    users = pd.read_csv(
        users_path,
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
        parse_dates=["install_timestamp_utc", "install_date"],
    )

    expected_rows = int(config["generation"]["number_of_users"])
    start_date = pd.Timestamp(config["generation"]["start_date"])
    end_date = pd.Timestamp(config["generation"]["end_date"])
    organic = users["acquisition_channel"] == "organic"
    apple_ads = users["acquisition_channel"] == "apple_search_ads"

    assert len(users) == expected_rows, "Unexpected row count"
    assert users["user_id"].notna().all(), "Null user_id values found"
    assert users["user_id"].is_unique, "Duplicate user_id values found"
    assert users["install_date"].between(start_date, end_date).all(), (
        "Installation dates outside the configured range"
    )
    assert (
        users["install_date"].dt.date
        == users["install_timestamp_utc"].dt.date
    ).all(), "install_date does not match install_timestamp_utc"
    assert users.loc[organic, "campaign_id"].isna().all(), (
        "Organic users must not have campaign IDs"
    )
    assert users.loc[~organic, "campaign_id"].notna().all(), (
        "Paid users must have campaign IDs"
    )
    assert (users.loc[apple_ads, "platform"] == "ios").all(), (
        "Apple Search Ads users must be on iOS"
    )

    return [
        f"PASS: row count = {len(users):,}",
        f"PASS: unique users = {users['user_id'].nunique():,}",
        "PASS: installation dates and timestamps are consistent",
        "PASS: organic and paid campaign rules are valid",
        "PASS: Apple Search Ads is limited to iOS",
    ]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--users", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    for result in validate_users_file(args.users, args.config):
        print(result)


if __name__ == "__main__":
    main()

