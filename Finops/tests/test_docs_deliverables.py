"""Verify that all required FinOpsFlow documentation deliverables exist."""

from __future__ import annotations

from pathlib import Path


REQUIRED_DOCS = [
    Path("README.md"),
    Path("docs/architecture.md"),
    Path("docs/project_report.md"),
    Path("docs/presentation_deck.md"),
    Path("docs/demo_script.md"),
]


def test_required_documentation_deliverables_exist() -> None:
    for doc_path in REQUIRED_DOCS:
        assert doc_path.exists(), f"Missing required deliverable: {doc_path}"
        content = doc_path.read_text(encoding="utf-8").strip()
        assert len(content) > 100, f"Deliverable appears empty: {doc_path}"
