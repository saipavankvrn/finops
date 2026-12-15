"""FinOps Open Cost and Usage Specification (FOCUS 1.0) target schema & validation.

Defines the canonical PyArrow schema and allowed categorical values so AWS,
Azure, and other cloud billing records normalize into one identical structure.
"""

from __future__ import annotations

import pandas as pd
import pyarrow as pa


FOCUS_VERSION = "1.0"

ALLOWED_CHARGE_CATEGORIES = frozenset({"Usage", "Purchase", "Tax", "Adjustment"})

ALLOWED_SERVICE_CATEGORIES = frozenset({
    "Compute",
    "Databases",
    "Storage",
    "Networking",
    "AI and Machine Learning",
    "Analytics",
    "Management and Governance",
    "Other",
})

# Canonical FOCUS 1.0 PyArrow schema (types enforced across every provider)
FOCUS_ARROW_SCHEMA = pa.schema([
    pa.field("BillingAccountId", pa.string(), nullable=False),
    pa.field("BillingAccountName", pa.string(), nullable=False),
    pa.field("BillingCurrency", pa.string(), nullable=False),
    pa.field("BillingPeriodStart", pa.timestamp("us", tz="UTC"), nullable=False),
    pa.field("BillingPeriodEnd", pa.timestamp("us", tz="UTC"), nullable=False),
    pa.field("ChargeCategory", pa.string(), nullable=False),
    pa.field("ChargePeriodStart", pa.timestamp("us", tz="UTC"), nullable=False),
    pa.field("ChargePeriodEnd", pa.timestamp("us", tz="UTC"), nullable=False),
    pa.field("BilledCost", pa.float64(), nullable=False),
    pa.field("EffectiveCost", pa.float64(), nullable=False),
    pa.field("ConsumedQuantity", pa.float64(), nullable=False),
    pa.field("ConsumedUnit", pa.string(), nullable=False),
    pa.field("ProviderName", pa.string(), nullable=False),
    pa.field("PublisherName", pa.string(), nullable=False),
    pa.field("RegionId", pa.string(), nullable=False),
    pa.field("ResourceId", pa.string(), nullable=False),
    pa.field("ServiceCategory", pa.string(), nullable=False),
    pa.field("ServiceName", pa.string(), nullable=False),
    pa.field("SubAccountId", pa.string(), nullable=False),
    pa.field("SubAccountName", pa.string(), nullable=False),
    pa.field("BusinessUnit", pa.string(), nullable=False),
    pa.field("Tags", pa.string(), nullable=False),
])

FOCUS_COLUMNS = [field.name for field in FOCUS_ARROW_SCHEMA]


def compute_billing_period(charge_start: pd.Series) -> tuple[pd.Series, pd.Series]:
    """Compute UTC month-start and month-end billing period bounds from ChargePeriodStart."""
    charge_naive = charge_start.dt.tz_convert(None)
    billing_start_naive = charge_naive.dt.normalize() - pd.to_timedelta(
        charge_naive.dt.day - 1, unit="D"
    )
    billing_start = billing_start_naive.dt.tz_localize("UTC")
    next_month_probe = billing_start_naive + pd.Timedelta(days=32)
    next_month_start = next_month_probe.dt.normalize() - pd.to_timedelta(
        next_month_probe.dt.day - 1, unit="D"
    )
    billing_end = (next_month_start - pd.Timedelta(seconds=1)).dt.tz_localize("UTC")
    return billing_start, billing_end


def enforce_focus_schema(table: pa.Table) -> pa.Table:
    """Reorder and cast a PyArrow table to strictly match FOCUS_ARROW_SCHEMA."""
    missing = [col for col in FOCUS_COLUMNS if col not in table.column_names]
    if missing:
        raise ValueError(f"Missing required FOCUS 1.0 columns: {missing}")
    return table.select(FOCUS_COLUMNS).cast(FOCUS_ARROW_SCHEMA)


def validate_focus_table(table: pa.Table) -> None:
    """Validate schema conformance, non-null constraints, and FOCUS categories."""
    if not table.schema.equals(FOCUS_ARROW_SCHEMA, check_metadata=False):
        raise ValueError(
            "Table schema does not match FOCUS 1.0 schema.\n"
            f"Expected: {FOCUS_ARROW_SCHEMA}\nActual: {table.schema}"
        )

    for field in FOCUS_ARROW_SCHEMA:
        if not field.nullable and table[field.name].null_count > 0:
            raise ValueError(
                f"Non-nullable FOCUS column '{field.name}' contains "
                f"{table[field.name].null_count} null(s)."
            )

    charge_vals = set(table["ChargeCategory"].to_pylist())
    invalid_charges = charge_vals - ALLOWED_CHARGE_CATEGORIES
    if invalid_charges:
        raise ValueError(f"Invalid ChargeCategory values: {sorted(invalid_charges)}")

    service_vals = set(table["ServiceCategory"].to_pylist())
    invalid_services = service_vals - ALLOWED_SERVICE_CATEGORIES
    if invalid_services:
        raise ValueError(f"Invalid ServiceCategory values: {sorted(invalid_services)}")
