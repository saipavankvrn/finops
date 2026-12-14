"""Unit tests for FOCUS 1.0 schema enforcement and AWS CUR normalizer."""

from __future__ import annotations

import numpy as np

from src.focus.aws_mapper import normalize_aws_cur
from src.focus.schema import FOCUS_ARROW_SCHEMA, validate_focus_table
from src.ingestion.generate_mock_billing import generate_aws_cur


def test_normalize_aws_cur_conforms_to_focus_schema() -> None:
    rng = np.random.default_rng(123)
    aws_df = generate_aws_cur(num_rows=50, start_date="2026-11-15", days=10, rng=rng)

    focus_table = normalize_aws_cur(aws_df)

    assert focus_table.num_rows == 50
    assert focus_table.schema.equals(FOCUS_ARROW_SCHEMA, check_metadata=False)
    validate_focus_table(focus_table)

    providers = set(focus_table["ProviderName"].to_pylist())
    assert providers == {"AWS"}

    billed_total = sum(focus_table["BilledCost"].to_pylist())
    assert round(billed_total, 4) == round(float(aws_df["lineItem/UnblendedCost"].sum()), 4)
    assert all(val >= 0 for val in focus_table["EffectiveCost"].to_pylist())
