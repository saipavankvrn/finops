"""End-to-end tests for the Day 5 unified multi-cloud FOCUS 1.0 pipeline."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

from src.focus.run_focus_pipeline import run_unified_focus_pipeline
from src.focus.schema import FOCUS_ARROW_SCHEMA
from src.ingestion.generate_mock_billing import generate_aws_cur, generate_azure_billing
from src.olap.db_setup import get_connection


def test_unified_focus_pipeline_combines_clouds_and_loads_duckdb(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    processed_dir = tmp_path / "processed"
    raw_dir.mkdir(parents=True)
    db_path = tmp_path / "test_finops.duckdb"

    rng = np.random.default_rng(55)
    aws_df = generate_aws_cur(num_rows=80, start_date="2026-11-15", days=7, rng=rng)
    azure_df = generate_azure_billing(num_rows=90, start_date="2026-11-15", days=7, rng=rng)

    aws_df.to_parquet(raw_dir / "aws_cur.parquet", index=False)
    azure_df.to_parquet(raw_dir / "azure_billing.parquet", index=False)

    result = run_unified_focus_pipeline(
        raw_dir=raw_dir,
        processed_dir=processed_dir,
        db_path=db_path,
    )

    assert result.total_rows == 170
    assert result.unified_parquet_path.exists()

    unified_table = pq.read_table(result.unified_parquet_path)
    assert unified_table.num_rows == 170
    assert unified_table.schema.equals(FOCUS_ARROW_SCHEMA, check_metadata=False)

    conn = get_connection(db_path=db_path)
    try:
        providers = dict(
            conn.execute(
                "SELECT ProviderName, COUNT(*) FROM focus.billing GROUP BY 1"
            ).fetchall()
        )
        assert providers == {"AWS": 80, "Azure": 90}

        invalid_rows = conn.execute(
            "SELECT COUNT(*) FROM focus.billing WHERE EffectiveCost IS NULL OR EffectiveCost < 0"
        ).fetchone()[0]
        assert invalid_rows == 0
    finally:
        conn.close()
