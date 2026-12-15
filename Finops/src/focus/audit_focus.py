"""Cross-cloud FOCUS 1.0 normalization audit.

Proves that AWS (e.g., Amazon EC2) and Azure (e.g., Virtual Machines)
normalize into the exact same FOCUS 1.0 schema, column types, and taxonomy.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from src.focus.schema import FOCUS_ARROW_SCHEMA, validate_focus_table


@dataclass(frozen=True)
class AuditResult:
    """Result of cross-cloud FOCUS 1.0 schema & compute parity check."""

    schema_identical: bool
    aws_rows: int
    azure_rows: int
    aws_ec2_rows: int
    azure_vm_rows: int
    aws_ec2_effective_cost: float
    azure_vm_effective_cost: float


def audit_cross_cloud_tables(aws_table: pa.Table, azure_table: pa.Table) -> AuditResult:
    """Verify both provider tables strictly conform to identical FOCUS 1.0 schema."""
    validate_focus_table(aws_table)
    validate_focus_table(azure_table)

    schema_identical = aws_table.schema.equals(azure_table.schema, check_metadata=False)
    if not schema_identical or not aws_table.schema.equals(FOCUS_ARROW_SCHEMA, check_metadata=False):
        raise ValueError("AWS and Azure FOCUS schemas do not match identically.")

    aws_df = aws_table.to_pandas()
    azure_df = azure_table.to_pandas()

    ec2_df = aws_df[aws_df["ServiceName"] == "Amazon Elastic Compute Cloud"]
    vm_df = azure_df[azure_df["ServiceName"] == "Virtual Machines"]

    if not ec2_df.empty and set(ec2_df["ServiceCategory"].unique()) != {"Compute"}:
        raise ValueError("AWS EC2 rows did not map exclusively to ServiceCategory='Compute'.")
    if not vm_df.empty and set(vm_df["ServiceCategory"].unique()) != {"Compute"}:
        raise ValueError("Azure VM rows did not map exclusively to ServiceCategory='Compute'.")

    return AuditResult(
        schema_identical=schema_identical,
        aws_rows=aws_table.num_rows,
        azure_rows=azure_table.num_rows,
        aws_ec2_rows=len(ec2_df),
        azure_vm_rows=len(vm_df),
        aws_ec2_effective_cost=float(ec2_df["EffectiveCost"].sum()),
        azure_vm_effective_cost=float(vm_df["EffectiveCost"].sum()),
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Audit cross-cloud AWS & Azure FOCUS 1.0 normalization parity."
    )
    parser.add_argument(
        "--aws-focus",
        type=Path,
        default=Path("data/processed/aws_focus.parquet"),
        help="Path to normalized AWS FOCUS Parquet file.",
    )
    parser.add_argument(
        "--azure-focus",
        type=Path,
        default=Path("data/processed/azure_focus.parquet"),
        help="Path to normalized Azure FOCUS Parquet file.",
    )
    args = parser.parse_args()

    for path in (args.aws_focus, args.azure_focus):
        if not path.exists():
            raise FileNotFoundError(
                f"Normalized FOCUS file missing: {path}. "
                "Run both `python -m src.focus.aws_mapper` and `python -m src.focus.azure_mapper` first."
            )

    aws_table = pq.read_table(args.aws_focus)
    azure_table = pq.read_table(args.azure_focus)
    result = audit_cross_cloud_tables(aws_table, azure_table)

    print("=== FOCUS 1.0 Cross-Cloud Normalization Audit ===")
    print(f"Schema Identical (22/22 columns & types): {result.schema_identical}")
    print(f"AWS FOCUS rows:   {result.aws_rows:>8,} | EC2 rows: {result.aws_ec2_rows:>6,} | EC2 EffectiveCost: ${result.aws_ec2_effective_cost:>12,.2f}")
    print(f"Azure FOCUS rows: {result.azure_rows:>8,} | VM rows:  {result.azure_vm_rows:>6,} | VM EffectiveCost:  ${result.azure_vm_effective_cost:>12,.2f}")

    aws_sample = aws_table.to_pandas().query("ServiceName == 'Amazon Elastic Compute Cloud'").head(1)
    az_sample = azure_table.to_pandas().query("ServiceName == 'Virtual Machines'").head(1)
    sample_cols = [
        "ProviderName",
        "ServiceCategory",
        "ServiceName",
        "ChargeCategory",
        "EffectiveCost",
        "ConsumedQuantity",
        "ConsumedUnit",
        "BusinessUnit",
    ]
    print("\nSide-by-Side Sample (AWS EC2 vs Azure VM in unified FOCUS 1.0 format):")
    print(aws_sample[sample_cols].to_string(index=False))
    print(az_sample[sample_cols].to_string(index=False))


if __name__ == "__main__":
    main()
