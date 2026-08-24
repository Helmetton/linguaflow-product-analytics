"""Generate synthetic daily LinguaFlow marketing-spend records."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.generate_users import load_config, validate_config
from src.validate_campaigns import load_campaigns


MARKETING_SPEND_COLUMNS = [
    "spend_id",
    "spend_date",
    "campaign_id",
    "acquisition_channel",
    "country",
    "platform",
    "impressions",
    "clicks",
    "installs",
    "spend_usd",
]


def build_active_campaign_dates(campaigns: pd.DataFrame) -> pd.DataFrame:
    """Return one row for every date on which each campaign is active."""
    records: list[dict[str, Any]] = []
    for campaign in campaigns.itertuples(index=False):
        for spend_date in pd.date_range(
            campaign.start_date, campaign.end_date, freq="D"
        ):
            records.append(
                {
                    "spend_date": spend_date.normalize(),
                    "campaign_id": campaign.campaign_id,
                    "acquisition_channel": campaign.acquisition_channel,
                    "country": campaign.country,
                    "platform": campaign.platform,
                }
            )
    return pd.DataFrame(records).sort_values(
        ["spend_date", "campaign_id"]
    ).reset_index(drop=True)


def _daily_install_counts(users: pd.DataFrame) -> pd.DataFrame:
    """Count paid installations at the marketing-spend grain."""
    paid_users = users.loc[users["campaign_id"].notna()].copy()
    paid_users["install_date"] = pd.to_datetime(
        paid_users["install_date"]
    ).dt.normalize()
    return (
        paid_users.groupby(
            ["campaign_id", "install_date"], as_index=False, dropna=False
        )
        .size()
        .rename(columns={"install_date": "spend_date", "size": "installs"})
    )


def generate_marketing_spend(
    users: pd.DataFrame,
    campaigns: pd.DataFrame,
    config: dict[str, Any],
) -> pd.DataFrame:
    """Generate one deterministic spend row per active campaign and date."""
    validate_config(config)
    spend_config = config["marketing_spend"]
    rng = np.random.default_rng(
        int(config["generation"]["seed"]) + int(spend_config["seed_offset"])
    )

    daily_spend = build_active_campaign_dates(campaigns)
    install_counts = _daily_install_counts(users)
    daily_spend = daily_spend.merge(
        install_counts,
        on=["campaign_id", "spend_date"],
        how="left",
        validate="one_to_one",
    )
    daily_spend["installs"] = daily_spend["installs"].fillna(0).astype("int64")

    assumptions = spend_config["channel_assumptions"]
    target_cpi = daily_spend["acquisition_channel"].map(
        {channel: values["target_cpi_usd"] for channel, values in assumptions.items()}
    ).astype(float)
    target_cpc = daily_spend["acquisition_channel"].map(
        {channel: values["target_cpc_usd"] for channel, values in assumptions.items()}
    ).astype(float)
    target_ctr = daily_spend["acquisition_channel"].map(
        {channel: values["target_ctr"] for channel, values in assumptions.items()}
    ).astype(float)

    variation = rng.normal(
        loc=1.0,
        scale=float(spend_config["daily_cpi_variation"]),
        size=len(daily_spend),
    )
    variation = np.clip(variation, 0.70, 1.30)
    zero_install_spend = target_cpi * float(
        spend_config["zero_install_spend_fraction"]
    )
    calculated_spend = daily_spend["installs"] * target_cpi * variation
    daily_spend["spend_usd"] = np.where(
        daily_spend["installs"] > 0,
        calculated_spend,
        zero_install_spend,
    ).round(2)

    estimated_clicks = np.rint(daily_spend["spend_usd"] / target_cpc).astype(int)
    daily_spend["clicks"] = np.maximum.reduce(
        [
            estimated_clicks,
            daily_spend["installs"].to_numpy(),
            np.ones(len(daily_spend), dtype=int),
        ]
    )
    estimated_impressions = np.rint(daily_spend["clicks"] / target_ctr).astype(int)
    daily_spend["impressions"] = np.maximum(
        estimated_impressions, daily_spend["clicks"]
    )

    daily_spend.insert(
        0,
        "spend_id",
        [f"spend_{index:07d}" for index in range(1, len(daily_spend) + 1)],
    )
    return daily_spend[MARKETING_SPEND_COLUMNS]


def write_marketing_spend(
    marketing_spend: pd.DataFrame, output_path: Path
) -> None:
    """Write marketing spend to CSV, creating the output directory if needed."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    marketing_spend.to_csv(output_path, index=False, date_format="%Y-%m-%d")


def load_users_for_spend(path: Path) -> pd.DataFrame:
    """Load the user fields required to generate daily spend."""
    return pd.read_csv(
        path,
        usecols=["user_id", "install_date", "campaign_id"],
        dtype={"user_id": "string", "campaign_id": "string"},
        parse_dates=["install_date"],
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--users", type=Path, required=True)
    parser.add_argument("--campaigns", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = load_config(args.config)
    users = load_users_for_spend(args.users)
    campaigns = load_campaigns(args.campaigns)
    marketing_spend = generate_marketing_spend(users, campaigns, config)
    write_marketing_spend(marketing_spend, args.output)

    print(f"Generated {len(marketing_spend):,} daily marketing-spend rows")
    print(f"Attributed installs: {marketing_spend['installs'].sum():,}")
    print(f"Total spend: ${marketing_spend['spend_usd'].sum():,.2f}")
    print(f"Output: {args.output}")


if __name__ == "__main__":
    main()
