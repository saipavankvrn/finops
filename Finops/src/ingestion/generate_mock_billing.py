"""Generate realistic, obfuscated mock AWS CUR and Azure billing Parquet files.

Outputs are written locally under data/raw/ so downstream FOCUS 1.0
normalization and OLAP ingestion steps can process them efficiently.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


AWS_SERVICES = [
    ("AmazonEC2", "Amazon Elastic Compute Cloud", "Compute", "Hrs", (0.04, 2.80)),
    ("AmazonRDS", "Amazon Relational Database Service", "Databases", "Hrs", (0.12, 4.50)),
    ("AmazonS3", "Amazon Simple Storage Service", "Storage", "GB-Mo", (0.02, 0.25)),
    ("AWSLambda", "AWS Lambda", "Compute", "Requests", (0.0001, 0.05)),
    ("AmazonEKS", "Amazon Elastic Kubernetes Service", "Compute", "Hrs", (0.10, 1.50)),
]

AZURE_SERVICES = [
    ("Virtual Machines", "Compute", "D4s v3", "Hours", (0.05, 3.10)),
    ("Azure SQL Database", "Databases", "Standard S3", "Hours", (0.15, 4.20)),
    ("Storage", "Storage", "Hot LRS", "GB", (0.018, 0.22)),
    ("Azure Kubernetes Service", "Compute", "Standard Node", "Hours", (0.10, 1.60)),
    ("Azure Functions", "Compute", "Execution Time", "Executions", (0.0002, 0.04)),
]

AWS_ACCOUNTS = [
    ("111122223333", "finops-prod-core"),
    ("222233334444", "finops-analytics"),
    ("333344445555", "finops-ml-platform"),
]

AZURE_SUBSCRIPTIONS = [
    ("sub-9a8b7c6d-0001", "az-prod-core"),
    ("sub-9a8b7c6d-0002", "az-analytics"),
    ("sub-9a8b7c6d-0003", "az-shared-infra"),
]

BUSINESS_UNITS = ["Platform", "Data-AI", "Customer-App", "Shared-Services"]


def generate_aws_cur(
    num_rows: int,
    start_date: str,
    days: int,
    rng: np.random.Generator,
) -> pd.DataFrame:
    """Create a synthetic AWS Cost & Usage Report (CUR) DataFrame."""
    base_ts = pd.Timestamp(start_date, tz="UTC")
    day_offsets = rng.integers(0, days, size=num_rows)
    hour_offsets = rng.integers(0, 24, size=num_rows)
    usage_start = base_ts + pd.to_timedelta(day_offsets, unit="D") + pd.to_timedelta(hour_offsets, unit="h")
    usage_end = usage_start + pd.Timedelta(hours=1)

    svc_idx = rng.integers(0, len(AWS_SERVICES), size=num_rows)
    acct_idx = rng.integers(0, len(AWS_ACCOUNTS), size=num_rows)
    regions = np.array(["us-east-1", "us-west-2", "ap-south-1", "eu-west-1"])
    line_types = np.array(["Usage", "Usage", "Usage", "DiscountedUsage", "SavingsPlanCoveredUsage"])

    service_codes = np.array([AWS_SERVICES[i][0] for i in svc_idx])
    product_names = np.array([AWS_SERVICES[i][1] for i in svc_idx])
    units = np.array([AWS_SERVICES[i][3] for i in svc_idx])

    quantities = np.round(rng.uniform(1.0, 120.0, size=num_rows), 4)
    unit_rates = np.array([
        rng.uniform(AWS_SERVICES[i][4][0], AWS_SERVICES[i][4][1]) for i in svc_idx
    ])
    unblended_cost = np.round(quantities * unit_rates, 6)

    # Inject a realistic EC2 deployment cost spike on day 18 before blended discount calc
    spike_mask = (day_offsets == min(18, days - 1)) & (service_codes == "AmazonEC2")
    unblended_cost[spike_mask] = np.round(unblended_cost[spike_mask] * 3.2, 6)

    blended_cost = np.round(unblended_cost * rng.uniform(0.92, 1.0, size=num_rows), 6)

    return pd.DataFrame({
        "identity/LineItemId": [f"aws-{i:08d}" for i in range(num_rows)],
        "lineItem/UsageAccountId": [AWS_ACCOUNTS[i][0] for i in acct_idx],
        "bill/PayerAccountId": "999900001111",
        "accountName": [AWS_ACCOUNTS[i][1] for i in acct_idx],
        "lineItem/LineItemType": rng.choice(line_types, size=num_rows),
        "lineItem/UsageStartDate": usage_start.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "lineItem/UsageEndDate": usage_end.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "product/servicecode": service_codes,
        "product/ProductName": product_names,
        "product/region": rng.choice(regions, size=num_rows),
        "lineItem/UsageAmount": quantities,
        "pricing/unit": units,
        "lineItem/CurrencyCode": "USD",
        "lineItem/UnblendedCost": unblended_cost,
        "lineItem/BlendedCost": blended_cost,
        "resourceTags/user:BusinessUnit": rng.choice(BUSINESS_UNITS, size=num_rows),
    })


def generate_azure_billing(
    num_rows: int,
    start_date: str,
    days: int,
    rng: np.random.Generator,
) -> pd.DataFrame:
    """Create a synthetic Azure Cost Management billing DataFrame."""
    base_date = pd.Timestamp(start_date)
    day_offsets = rng.integers(0, days, size=num_rows)
    usage_dates = (base_date + pd.to_timedelta(day_offsets, unit="D")).strftime("%Y-%m-%d")

    svc_idx = rng.integers(0, len(AZURE_SERVICES), size=num_rows)
    sub_idx = rng.integers(0, len(AZURE_SUBSCRIPTIONS), size=num_rows)
    locations = np.array(["eastus", "centralindia", "westeurope", "westus2"])
    charge_types = np.array(["Usage", "Usage", "Usage", "Purchase"])

    meter_cats = np.array([AZURE_SERVICES[i][0] for i in svc_idx])
    meter_subcats = np.array([AZURE_SERVICES[i][1] for i in svc_idx])
    meter_names = np.array([AZURE_SERVICES[i][2] for i in svc_idx])
    units = np.array([AZURE_SERVICES[i][3] for i in svc_idx])

    quantities = np.round(rng.uniform(1.0, 100.0, size=num_rows), 4)
    unit_prices = np.array([
        rng.uniform(AZURE_SERVICES[i][4][0], AZURE_SERVICES[i][4][1]) for i in svc_idx
    ])
    cost_in_billing = np.round(quantities * unit_prices, 6)

    return pd.DataFrame({
        "RecordId": [f"az-{i:08d}" for i in range(num_rows)],
        "SubscriptionId": [AZURE_SUBSCRIPTIONS[i][0] for i in sub_idx],
        "SubscriptionName": [AZURE_SUBSCRIPTIONS[i][1] for i in sub_idx],
        "Date": usage_dates,
        "MeterCategory": meter_cats,
        "MeterSubCategory": meter_subcats,
        "MeterName": meter_names,
        "ResourceLocation": rng.choice(locations, size=num_rows),
        "ChargeType": rng.choice(charge_types, size=num_rows),
        "Quantity": quantities,
        "UnitOfMeasure": units,
        "BillingCurrencyCode": "USD",
        "CostInBillingCurrency": cost_in_billing,
        "Tags": [f'{{"BusinessUnit":"{bu}"}}' for bu in rng.choice(BUSINESS_UNITS, size=num_rows)],
    })


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate mock AWS CUR and Azure billing Parquet files."
    )
    parser.add_argument(
        "--rows",
        type=int,
        default=50_000,
        help="Number of rows to generate per cloud provider (default: 50000).",
    )
    parser.add_argument(
        "--start-date",
        type=str,
        default="2026-11-15",
        help="Start date (YYYY-MM-DD) for billing records.",
    )
    parser.add_argument(
        "--days",
        type=int,
        default=30,
        help="Number of billing days to span (default: 30).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("data/raw"),
        help="Directory where raw Parquet files will be written.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for reproducibility.",
    )
    args = parser.parse_args()

    rng = np.random.default_rng(args.seed)
    args.output_dir.mkdir(parents=True, exist_ok=True)

    aws_df = generate_aws_cur(args.rows, args.start_date, args.days, rng)
    azure_df = generate_azure_billing(args.rows, args.start_date, args.days, rng)

    aws_path = args.output_dir / "aws_cur.parquet"
    azure_path = args.output_dir / "azure_billing.parquet"

    aws_df.to_parquet(aws_path, index=False, compression="snappy")
    azure_df.to_parquet(azure_path, index=False, compression="snappy")

    print(f"Generated AWS CUR: {len(aws_df):,} rows -> {aws_path}")
    print(f"  Total UnblendedCost: ${aws_df['lineItem/UnblendedCost'].sum():,.2f}")
    print(f"Generated Azure Billing: {len(azure_df):,} rows -> {azure_path}")
    print(f"  Total CostInBillingCurrency: ${azure_df['CostInBillingCurrency'].sum():,.2f}")


if __name__ == "__main__":
    main()
