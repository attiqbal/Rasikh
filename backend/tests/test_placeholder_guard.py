"""Placeholder guard (red-team H4): placeholder or unofficial data never becomes reported
evidence, and any standards file in content/ declares its provenance."""

import json
from pathlib import Path

import pytest

from app.modules.standards.provenance import (
    PlaceholderInEvidence,
    Provenance,
    label_for,
    require_official,
)

CONTENT = Path(__file__).resolve().parents[2] / "content/standards"


def test_only_official_data_feeds_evidence() -> None:
    require_official(Provenance.OFFICIAL, "bands")
    for p in (Provenance.PLACEHOLDER, Provenance.UNOFFICIAL_MAPPING):
        with pytest.raises(PlaceholderInEvidence):
            require_official(p, "bands")
        assert label_for(p)
    assert label_for(Provenance.OFFICIAL) is None


def test_every_standards_file_declares_provenance() -> None:
    for f in sorted(CONTENT.rglob("*.json")) if CONTENT.exists() else []:
        data = json.loads(f.read_text())
        assert data.get("provenance") in {p.value for p in Provenance}, f"{f} has no provenance"
        if data["provenance"] == Provenance.OFFICIAL:
            assert data.get("source"), f"{f} is marked official without a source"
