"""Normalize AWS Cost & Usage Reports (CUR) into the FinOps FOCUS 1.0 schema."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from src.focus.schema import FOCUS_ARROW_SCHEMA, enforce_focus_schema, validate_focus_table


AWS_SERVICE_CATEGORY_MAP = {
    "AmazonEC2": "Compute",
    "AWSLambda": "Compute",
    "AmazonEKS": "Compute",
    "AmazonRDS": "Databases",
    "AmazonS3": "Storage",
}

AWS_CHARGE_CATEGORY_MAP = {
    "Usage": "Usage",
    "DiscountedUsage": "Usage",
    "SavingsPlanCoveredUsage": "Usage",
    "Fee": "Purchase",
    "RIFee": "Purchase",
    "SavingsPlanUpfrontFee": "Purchase",
    "Tax": "Tax",
    "Refund": "Adjustment",
    "Credit": "Adjustment",
}


def normalize_aws_cur(aws_df: pd.DataFrame) -> pa.Table:
    """Transform a raw AWS CUR DataFrame into a validated FOCUS 1.0 PyArrow table."""
    if aws_df.empty:
        return pa.Table.from_pylist([], schema=FOCUS_ARROW_SCHEMA)

    charge_start = pd.to_datetime(aws_df["lineItem/UsageStartDate"], utc=True)
    charge_end = pd.to_datetime(aws_df["lineItem/UsageEndDate"], utc=True)

    charge_naive = charge_start.dt.tz_convert(None)
    billing_start_naive = charge_naive.dt.normalize() - pd.to_timedelta(charge_naive.dt.day - 1, unit="D")
    billing_start = billing_start_naive.dt.tz_localize("UTC")
    next_month_probe = billing_start_naive + pd.Timedelta(days=32)
    next_month_start = next_month_probe.dt.normalize() - pd.to_timedelta(next_month_probe.dt.day - 1, unit="D")
    billing_end = (next_month_start - pd.Timedelta(seconds=1)).dt.tz_localize("UTC")

    billed_cost = aws_df["lineItem/UnblendedCost"].astype("float64")
    effective_cost = (
        aws_df["lineItem/BlendedCost"].fillna(billed_cost).astype("float64")
        if "lineItem/BlendedCost" in aws_df.columns
        else billed_cost
    )

    business_units = aws_df["resourceTags/user:BusinessUnit"].fillna("Unallocated").astype(str)
    tags_json = [json.dumps({"BusinessUnit": bu}) for bu in business_units]

    normalized_df = pd.DataFrame({
        "BillingAccountId": aws_df["bill/PayerAccountId"].astype(str),
        "BillingAccountName": "aws-enterprise-payer",
        "BillingCurrency": aws_df["lineItem/CurrencyCode"].fillna("USD").astype(str),
        "BillingPeriodStart": billing_start,
        "BillingPeriodEnd": billing_end,
        "ChargeCategory": (
            aws_df["lineItem/LineItemType"].map(AWS_CHARGE_CATEGORY_MAP).fillna("Usage")
        ),
        "ChargePeriodStart": charge_start,
        "ChargePeriodEnd": charge_end,
        "BilledCost": billed_cost,
        "EffectiveCost": effective_cost,
        "ConsumedQuantity": aws_df["lineItem/UsageAmount"].astype("float64"),
        "ConsumedUnit": aws_df["pricing/unit"].fillna("Units").astype(str),
        "ProviderName": "AWS",
        "PublisherName": "Amazon Web Services",
        "RegionId": aws_df["product/region"].fillna("global").astype(str),
        "ResourceId": aws_df["identity/LineItemId"].astype(str),
        "ServiceCategory": (
            aws_df["product/servicecode"].map(AWS_SERVICE_CATEGORY_MAP).fillna("Other")
        ),
        "ServiceName": aws_df["product/ProductName"].astype(str),
        "SubAccountId": aws_df["lineItem/UsageAccountId"].astype(str),
        "SubAccountName": aws_df["accountName"].astype(str),
        "BusinessUnit": business_units,
        "Tags": tags_json,
    })

    table = pa.Table.from_pandas(normalized_df, preserve_index=False)
    table = enforce_focus_schema(table)
    validate_focus_table(table)
    return table


def run_aws_normalization(
    input_path: Path = Path("data/raw/aws_cur.parquet"),
    output_path: Path = Path("data/processed/aws_focus.parquet"),
) -> pa.Table:
    """Read raw AWS CUR Parquet, normalize to FOCUS 1.0, and write processed Parquet."""
    if not input_path.exists():
        raise FileNotFoundError(
            f"Raw AWS CUR file not found: {input_path}. "
            "Run `python -m src.ingestion.generate_mock_billing` first."
        )

    aws_df = pd.read_parquet(input_path)
    focus_table = normalize_aws_cur(aws_df)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(focus_table, output_path, compression="snappy")
    return focus_table


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Normalize AWS CUR Parquet data into FOCUS 1.0 format."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("data/raw/aws_cur.parquet"),
        help="Input raw AWS CUR Parquet path.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/processed/aws_focus.parquet"),
        help="Output normalized FOCUS Parquet path.",
    )
    args = parser.parse_args()

    table = run_aws_normalization(input_path=args.input, output_path=args.output)
    df = table.to_pandas()
    print(f"Normalized AWS CUR -> FOCUS 1.0: {len(df):,} rows -> {args.output}")
    print(f"  Total BilledCost:    ${df['BilledCost'].sum():,.2f}")
    print(f"  Total EffectiveCost: ${df['EffectiveCost'].sum():,.2f}")
    print("\nSpend by ServiceCategory:")
    for category, spend in df.groupby("ServiceCategory")["EffectiveCost"].sum().sort_values(ascending=False).items():
        print(f"  {category:<22} ${spend:>14,.2f}")


if __name__ == "__main__":
    main()
