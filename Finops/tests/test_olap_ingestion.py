"""Tests for Day 2 OLAP setup and raw Parquet ingestion."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from src.ingestion.generate_mock_billing import generate_aws_cur, generate_azure_billing
from src.ingestion.load_raw_olap import ingest_raw_billing
from src.olap.db_setup import get_connection


def test_ingest_raw_billing_loads_both_clouds(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir(parents=True)
    db_path = tmp_path / "test_finops.duckdb"

    rng = np.random.default_rng(7)
    aws_df = generate_aws_cur(num_rows=100, start_date="2026-11-15", days=5, rng=rng)
    azure_df = generate_azure_billing(num_rows=120, start_date="2026-11-15", days=5, rng=rng)

    aws_df.to_parquet(raw_dir / "aws_cur.parquet", index=False)
    azure_df.to_parquet(raw_dir / "azure_billing.parquet", index=False)

    stats = ingest_raw_billing(raw_dir=raw_dir, db_path=db_path)

    assert len(stats) == 2
    assert stats[0].table_name == "raw.aws_cur"
    assert stats[0].row_count == 100
    assert stats[1].table_name == "raw.azure_billing"
    assert stats[1].row_count == 120

    conn = get_connection(db_path=db_path)
    try:
        schemas = {
            row[0]
            for row in conn.execute(
                "SELECT schema_name FROM information_schema.schemata"
            ).fetchall()
        }
        assert {"raw", "focus", "marts"}.issubset(schemas)
    finally:
        conn.close()
