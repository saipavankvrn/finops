"""Unit tests for Azure FOCUS 1.0 normalizer and cross-cloud parity audit."""

from __future__ import annotations

import numpy as np

from src.focus.audit_focus import audit_cross_cloud_tables
from src.focus.aws_mapper import normalize_aws_cur
from src.focus.azure_mapper import extract_business_unit, normalize_azure_billing
from src.focus.schema import FOCUS_ARROW_SCHEMA, validate_focus_table
from src.ingestion.generate_mock_billing import generate_aws_cur, generate_azure_billing


def test_extract_business_unit_handles_valid_and_malformed_tags() -> None:
    assert extract_business_unit('{"BusinessUnit":"Data-AI"}') == "Data-AI"
    assert extract_business_unit("not-json") == "Unallocated"
    assert extract_business_unit(None) == "Unallocated"


def test_normalize_azure_billing_conforms_to_focus_schema() -> None:
    rng = np.random.default_rng(99)
    azure_df = generate_azure_billing(num_rows=60, start_date="2026-11-15", days=10, rng=rng)

    focus_table = normalize_azure_billing(azure_df)

    assert focus_table.num_rows == 60
    assert focus_table.schema.equals(FOCUS_ARROW_SCHEMA, check_metadata=False)
    validate_focus_table(focus_table)
    assert set(focus_table["ProviderName"].to_pylist()) == {"Azure"}
    assert round(sum(focus_table["EffectiveCost"].to_pylist()), 4) == round(
        float(azure_df["CostInBillingCurrency"].sum()), 4
    )


def test_aws_ec2_and_azure_vm_map_to_identical_focus_schema() -> None:
    rng = np.random.default_rng(2026)
    aws_df = generate_aws_cur(num_rows=200, start_date="2026-11-15", days=10, rng=rng)
    azure_df = generate_azure_billing(num_rows=200, start_date="2026-11-15", days=10, rng=rng)

    aws_focus = normalize_aws_cur(aws_df)
    azure_focus = normalize_azure_billing(azure_df)

    result = audit_cross_cloud_tables(aws_focus, azure_focus)

    assert result.schema_identical is True
    assert result.aws_ec2_rows > 0
    assert result.azure_vm_rows > 0
    assert result.aws_ec2_effective_cost > 0
    assert result.azure_vm_effective_cost > 0
