"""Normalize Azure Cost Management billing exports into the FinOps FOCUS 1.0 schema."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from src.focus.schema import (
    FOCUS_ARROW_SCHEMA,
    compute_billing_period,
    enforce_focus_schema,
    validate_focus_table,
)


AZURE_SERVICE_CATEGORY_MAP = {
    "Virtual Machines": "Compute",
    "Azure Kubernetes Service": "Compute",
    "Azure Functions": "Compute",
    "Azure SQL Database": "Databases",
    "Storage": "Storage",
}

AZURE_CHARGE_CATEGORY_MAP = {
    "Usage": "Usage",
    "Purchase": "Purchase",
    "Tax": "Tax",
    "Refund": "Adjustment",
    "Credit": "Adjustment",
}


def extract_business_unit(raw_tags: object) -> str:
    """Safely extract BusinessUnit from an Azure JSON tags string."""
    if not isinstance(raw_tags, str) or not raw_tags.strip():
        return "Unallocated"
    try:
        parsed = json.loads(raw_tags)
    except json.JSONDecodeError:
        return "Unallocated"
    if isinstance(parsed, dict):
        value = parsed.get("BusinessUnit")
        if isinstance(value, str) and value.strip():
            return value.strip()
    return "Unallocated"


def normalize_azure_billing(azure_df: pd.DataFrame) -> pa.Table:
    """Transform a raw Azure billing DataFrame into a validated FOCUS 1.0 PyArrow table."""
    if azure_df.empty:
        return pa.Table.from_pylist([], schema=FOCUS_ARROW_SCHEMA)

    charge_start = pd.to_datetime(azure_df["Date"], utc=True)
    charge_end = charge_start + pd.Timedelta(hours=23, minutes=59, seconds=59)
    billing_start, billing_end = compute_billing_period(charge_start)

    cost = azure_df["CostInBillingCurrency"].astype("float64")
    tags_series = azure_df["Tags"].fillna("{}").astype(str)
    business_units = [extract_business_unit(raw) for raw in tags_series]

    normalized_df = pd.DataFrame({
        "BillingAccountId": "ea-00001111",
        "BillingAccountName": "azure-enterprise-billing",
        "BillingCurrency": azure_df["BillingCurrencyCode"].fillna("USD").astype(str),
        "BillingPeriodStart": billing_start,
        "BillingPeriodEnd": billing_end,
        "ChargeCategory": (
            azure_df["ChargeType"].map(AZURE_CHARGE_CATEGORY_MAP).fillna("Usage")
        ),
        "ChargePeriodStart": charge_start,
        "ChargePeriodEnd": charge_end,
        "BilledCost": cost,
        "EffectiveCost": cost,
        "ConsumedQuantity": azure_df["Quantity"].astype("float64"),
        "ConsumedUnit": azure_df["UnitOfMeasure"].fillna("Units").astype(str),
        "ProviderName": "Azure",
        "PublisherName": "Microsoft",
        "RegionId": azure_df["ResourceLocation"].fillna("global").astype(str),
        "ResourceId": azure_df["RecordId"].astype(str),
        "ServiceCategory": (
            azure_df["MeterCategory"].map(AZURE_SERVICE_CATEGORY_MAP).fillna("Other")
        ),
        "ServiceName": azure_df["MeterCategory"].astype(str),
        "SubAccountId": azure_df["SubscriptionId"].astype(str),
        "SubAccountName": azure_df["SubscriptionName"].astype(str),
        "BusinessUnit": business_units,
        "Tags": tags_series,
    })

    table = pa.Table.from_pandas(normalized_df, preserve_index=False)
    table = enforce_focus_schema(table)
    validate_focus_table(table)
    return table


def run_azure_normalization(
    input_path: Path = Path("data/raw/azure_billing.parquet"),
    output_path: Path = Path("data/processed/azure_focus.parquet"),
) -> pa.Table:
    """Read raw Azure billing Parquet, normalize to FOCUS 1.0, and write processed Parquet."""
    if not input_path.exists():
        raise FileNotFoundError(
            f"Raw Azure billing file not found: {input_path}. "
            "Run `python -m src.ingestion.generate_mock_billing` first."
        )

    azure_df = pd.read_parquet(input_path)
    focus_table = normalize_azure_billing(azure_df)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(focus_table, output_path, compression="snappy")
    return focus_table


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Normalize Azure billing Parquet data into FOCUS 1.0 format."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("data/raw/azure_billing.parquet"),
        help="Input raw Azure billing Parquet path.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/processed/azure_focus.parquet"),
        help="Output normalized FOCUS Parquet path.",
    )
    args = parser.parse_args()

    table = run_azure_normalization(input_path=args.input, output_path=args.output)
    df = table.to_pandas()
    print(f"Normalized Azure Billing -> FOCUS 1.0: {len(df):,} rows -> {args.output}")
    print(f"  Total BilledCost:    ${df['BilledCost'].sum():,.2f}")
    print(f"  Total EffectiveCost: ${df['EffectiveCost'].sum():,.2f}")
    print("\nSpend by ServiceCategory:")
    for category, spend in df.groupby("ServiceCategory")["EffectiveCost"].sum().sort_values(ascending=False).items():
        print(f"  {category:<22} ${spend:>14,.2f}")


if __name__ == "__main__":
    main()
