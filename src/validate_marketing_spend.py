"""Validate LinguaFlow marketing spend and cross-table reconciliation."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.generate_marketing_spend import (
    MARKETING_SPEND_COLUMNS,
    build_active_campaign_dates,
)
from src.generate_users import load_config
from src.validate_campaigns import load_campaigns


def load_marketing_spend(path: Path) -> pd.DataFrame:
    """Load daily marketing spend with stable analytical types."""
    return pd.read_csv(
        path,
        dtype={
            "spend_id": "string",
            "campaign_id": "string",
            "acquisition_channel": "string",
            "country": "string",
            "platform": "string",
            "impressions": "int64",
            "clicks": "int64",
            "installs": "int64",
            "spend_usd": "float64",
        },
        parse_dates=["spend_date"],
    )


def load_users_for_validation(path: Path) -> pd.DataFrame:
    """Load user fields required to reconcile attributed installs."""
    return pd.read_csv(
        path,
        usecols=["user_id", "install_date", "campaign_id"],
        dtype={"user_id": "string", "campaign_id": "string"},
        parse_dates=["install_date"],
    )


def _expected_install_counts(users: pd.DataFrame) -> pd.DataFrame:
    paid_users = users.loc[users["campaign_id"].notna()].copy()
    paid_users["install_date"] = pd.to_datetime(
        paid_users["install_date"]
    ).dt.normalize()
    return (
        paid_users.groupby(["campaign_id", "install_date"], as_index=False)
        .size()
        .rename(columns={"install_date": "spend_date", "size": "expected_installs"})
    )


def validate_marketing_spend(
    marketing_spend: pd.DataFrame,
    campaigns: pd.DataFrame,
    users: pd.DataFrame,
    config: dict[str, Any],
) -> dict[str, int | float]:
    """Assert the spend contract and return a compact quality profile."""
    missing_columns = set(MARKETING_SPEND_COLUMNS) - set(marketing_spend.columns)
    assert not missing_columns, f"Missing marketing-spend columns: {missing_columns}"
    assert marketing_spend["spend_id"].notna().all(), "Null spend IDs found"
    assert marketing_spend["spend_id"].is_unique, "Duplicate spend IDs found"
    assert not marketing_spend.duplicated(
        ["spend_date", "campaign_id"]
    ).any(), "Duplicate campaign-date rows found"

    numeric_columns = ["impressions", "clicks", "installs", "spend_usd"]
    assert np.isfinite(marketing_spend[numeric_columns].to_numpy()).all(), (
        "Non-finite marketing measures found"
    )
    assert (marketing_spend[numeric_columns] >= 0).all().all(), (
        "Negative marketing measures found"
    )
    assert (marketing_spend["spend_usd"] > 0).all(), (
        "Active campaign-days must retain positive spend"
    )
    assert (marketing_spend["clicks"] <= marketing_spend["impressions"]).all(), (
        "Clicks cannot exceed impressions"
    )
    assert (marketing_spend["installs"] <= marketing_spend["clicks"]).all(), (
        "Installs cannot exceed clicks"
    )

    expected_dates = build_active_campaign_dates(campaigns)[
        ["spend_date", "campaign_id"]
    ]
    actual_dates = marketing_spend[["spend_date", "campaign_id"]].copy()
    date_coverage = expected_dates.merge(
        actual_dates,
        on=["spend_date", "campaign_id"],
        how="outer",
        indicator=True,
        validate="one_to_one",
    )
    assert (date_coverage["_merge"] == "both").all(), (
        "Missing or unexpected active campaign-date rows found"
    )

    enriched = marketing_spend.merge(
        campaigns,
        on="campaign_id",
        how="left",
        validate="many_to_one",
        suffixes=("_spend", "_campaign"),
    )
    assert enriched["campaign_name"].notna().all(), "Orphan campaign IDs found"
    for dimension in ["acquisition_channel", "country", "platform"]:
        assert (
            enriched[f"{dimension}_spend"]
            == enriched[f"{dimension}_campaign"]
        ).all(), f"Spend {dimension} disagrees with campaigns"
    assert enriched["spend_date"].between(
        enriched["start_date"], enriched["end_date"]
    ).all(), "Spend rows fall outside campaign active dates"

    expected_installs = _expected_install_counts(users)
    reconciled = marketing_spend.merge(
        expected_installs,
        on=["campaign_id", "spend_date"],
        how="left",
        validate="one_to_one",
    )
    reconciled["expected_installs"] = (
        reconciled["expected_installs"].fillna(0).astype("int64")
    )
    assert (reconciled["installs"] == reconciled["expected_installs"]).all(), (
        "Marketing installs do not reconcile with paid users"
    )

    expected_paid_installs = int(users["campaign_id"].notna().sum())
    assert int(marketing_spend["installs"].sum()) == expected_paid_installs, (
        "Total marketing installs do not match paid users"
    )

    configured_channels = set(config["marketing_spend"]["channel_assumptions"])
    assert set(marketing_spend["acquisition_channel"]) == configured_channels, (
        "Marketing-spend channels disagree with the configuration"
    )

    return {
        "row_count": int(len(marketing_spend)),
        "campaign_count": int(marketing_spend["campaign_id"].nunique()),
        "attributed_installs": int(marketing_spend["installs"].sum()),
        "zero_install_days": int((marketing_spend["installs"] == 0).sum()),
        "total_spend_usd": float(marketing_spend["spend_usd"].sum()),
    }


def validate_marketing_spend_file(
    marketing_spend_path: Path,
    campaigns_path: Path,
    users_path: Path,
    config_path: Path,
) -> list[str]:
    """Validate generated CSV files and return readable results."""
    marketing_spend = load_marketing_spend(marketing_spend_path)
    campaigns = load_campaigns(campaigns_path)
    users = load_users_for_validation(users_path)
    config = load_config(config_path)
    profile = validate_marketing_spend(marketing_spend, campaigns, users, config)
    return [
        f"PASS: marketing-spend rows = {profile['row_count']:,}",
        f"PASS: active paid campaigns = {profile['campaign_count']:,}",
        f"PASS: attributed installs = {profile['attributed_installs']:,}",
        f"PASS: zero-install campaign-days retained = {profile['zero_install_days']:,}",
        f"PASS: total synthetic spend = ${profile['total_spend_usd']:,.2f}",
        "PASS: campaign dates and denormalized dimensions are valid",
        "PASS: daily installs reconcile exactly with paid users",
    ]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--marketing-spend", type=Path, required=True)
    parser.add_argument("--campaigns", type=Path, required=True)
    parser.add_argument("--users", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    for result in validate_marketing_spend_file(
        args.marketing_spend,
        args.campaigns,
        args.users,
        args.config,
    ):
        print(result)


if __name__ == "__main__":
    main()
