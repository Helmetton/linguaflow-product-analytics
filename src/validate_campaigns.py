"""Validate LinguaFlow campaigns and their relationships to paid users."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import pandas as pd

from src.generate_campaigns import CAMPAIGN_COLUMNS
from src.generate_users import load_config


def load_campaigns(path: Path) -> pd.DataFrame:
    """Load campaigns with stable analytical types."""
    return pd.read_csv(
        path,
        dtype={
            "campaign_id": "string",
            "campaign_name": "string",
            "acquisition_channel": "string",
            "country": "string",
            "platform": "string",
        },
        parse_dates=["start_date", "end_date"],
    )


def load_users(path: Path) -> pd.DataFrame:
    """Load user fields required for campaign-integrity checks."""
    return pd.read_csv(
        path,
        usecols=[
            "user_id",
            "install_date",
            "country",
            "platform",
            "acquisition_channel",
            "campaign_id",
        ],
        dtype={
            "user_id": "string",
            "country": "string",
            "platform": "string",
            "acquisition_channel": "string",
            "campaign_id": "string",
        },
        parse_dates=["install_date"],
    )


def validate_campaigns(
    campaigns: pd.DataFrame, users: pd.DataFrame, config: dict[str, Any]
) -> dict[str, int]:
    """Assert the campaign contract and return a compact quality profile."""
    missing_columns = set(CAMPAIGN_COLUMNS) - set(campaigns.columns)
    assert not missing_columns, f"Missing campaign columns: {missing_columns}"
    assert campaigns["campaign_id"].notna().all(), "Null campaign IDs found"
    assert campaigns["campaign_id"].is_unique, "Duplicate campaign IDs found"
    assert (campaigns["acquisition_channel"] != "organic").all(), (
        "Organic acquisition must not appear in campaigns"
    )
    assert (campaigns["start_date"] <= campaigns["end_date"]).all(), (
        "Campaign start_date must not follow end_date"
    )
    apple_ads = campaigns["acquisition_channel"] == "apple_search_ads"
    assert (campaigns.loc[apple_ads, "platform"] == "ios").all(), (
        "Apple Search Ads campaigns must target iOS"
    )
    assert set(campaigns["country"]).issubset(config["countries"]), (
        "Unknown campaign countries found"
    )
    assert set(campaigns["platform"]).issubset(config["platforms"]), (
        "Unknown campaign platforms found"
    )

    paid_users = users.loc[users["acquisition_channel"] != "organic"].copy()
    enriched = paid_users.merge(
        campaigns,
        on="campaign_id",
        how="left",
        validate="many_to_one",
        suffixes=("_user", "_campaign"),
    )
    assert enriched["campaign_name"].notna().all(), "Orphan campaign IDs found"
    assert (
        enriched["acquisition_channel_user"]
        == enriched["acquisition_channel_campaign"]
    ).all(), "User acquisition channel disagrees with campaigns"
    assert (enriched["country_user"] == enriched["country_campaign"]).all(), (
        "User country disagrees with campaigns"
    )
    assert (enriched["platform_user"] == enriched["platform_campaign"]).all(), (
        "User platform disagrees with campaigns"
    )
    assert enriched["install_date"].between(
        enriched["start_date"], enriched["end_date"]
    ).all(), "Paid users reference inactive campaigns"

    return {
        "campaign_count": int(len(campaigns)),
        "paid_user_count": int(len(paid_users)),
        "channel_count": int(campaigns["acquisition_channel"].nunique()),
    }


def validate_campaigns_file(
    campaigns_path: Path, users_path: Path, config_path: Path
) -> list[str]:
    """Validate campaign and user CSV files and return readable results."""
    campaigns = load_campaigns(campaigns_path)
    users = load_users(users_path)
    config = load_config(config_path)
    profile = validate_campaigns(campaigns, users, config)
    return [
        f"PASS: paid campaigns = {profile['campaign_count']:,}",
        f"PASS: paid users linked = {profile['paid_user_count']:,}",
        "PASS: campaign IDs are unique and exclude organic acquisition",
        "PASS: campaign dimensions agree with paid users",
        "PASS: every paid installation occurs during an active campaign",
    ]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--campaigns", type=Path, required=True)
    parser.add_argument("--users", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    for result in validate_campaigns_file(
        args.campaigns, args.users, args.config
    ):
        print(result)


if __name__ == "__main__":
    main()
