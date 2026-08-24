"""Generate the synthetic LinguaFlow paid-campaign dimension."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import pandas as pd

from src.generate_users import load_config, validate_config


CAMPAIGN_COLUMNS = [
    "campaign_id",
    "campaign_name",
    "acquisition_channel",
    "country",
    "platform",
    "start_date",
    "end_date",
]


def generate_campaigns(config: dict[str, Any]) -> pd.DataFrame:
    """Generate one deterministic row per configured paid campaign."""
    validate_config(config)
    records: list[dict[str, Any]] = []

    for platform, channel_weights in config["channels_by_platform"].items():
        for channel in channel_weights:
            if channel == "organic":
                continue
            for country in config["countries"]:
                for period in config["campaigns"]["periods"]:
                    campaign_number = int(period["campaign_number"])
                    campaign_id = (
                        f"{channel}_{country.lower()}_{platform}_"
                        f"{campaign_number:02d}"
                    )
                    records.append(
                        {
                            "campaign_id": campaign_id,
                            "campaign_name": (
                                f"{channel.replace('_', ' ').title()} "
                                f"{country} {platform.title()} "
                                f"{campaign_number:02d}"
                            ),
                            "acquisition_channel": channel,
                            "country": country,
                            "platform": platform,
                            "start_date": pd.Timestamp(period["start_date"]).date(),
                            "end_date": pd.Timestamp(period["end_date"]).date(),
                        }
                    )

    campaigns = pd.DataFrame(records, columns=CAMPAIGN_COLUMNS)
    return campaigns.sort_values("campaign_id").reset_index(drop=True)


def write_campaigns(campaigns: pd.DataFrame, output_path: Path) -> None:
    """Write campaigns to CSV, creating the output directory when needed."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    campaigns.to_csv(output_path, index=False)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = load_config(args.config)
    campaigns = generate_campaigns(config)
    write_campaigns(campaigns, args.output)

    print(f"Generated {len(campaigns):,} paid campaigns")
    print(
        "Campaign range: "
        f"{campaigns['start_date'].min()} to {campaigns['end_date'].max()}"
    )
    print(f"Output: {args.output}")


if __name__ == "__main__":
    main()
