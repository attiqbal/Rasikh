"""Placeholder guard (red-team H4). Partner data (frameworks, cut-offs, weights, mappings) is
loaded from files marked official or placeholder. Placeholder data may drive practice and demos,
but it is never shown as official and never feeds reported evidence. This is not a setting."""

from enum import StrEnum


class Provenance(StrEnum):
    OFFICIAL = "official"  # from the ministry or a contracted partner, with a source reference
    PLACEHOLDER = "placeholder"  # drafted by Rasikh until a partner supplies the real data
    UNOFFICIAL_MAPPING = "unofficial_mapping"  # Rasikh's own mapping (H5), labelled as such


PLACEHOLDER_LABEL = "Placeholder: not official. Drafted by Rasikh until a partner supplies it."
UNOFFICIAL_LABEL = "Unofficial, mapped by Rasikh."


class PlaceholderInEvidence(ValueError):
    pass


def require_official(provenance: Provenance, what: str) -> None:
    """Call before any placeholder-capable data feeds a report, export or national figure."""
    if provenance is not Provenance.OFFICIAL:
        raise PlaceholderInEvidence(
            f"{what} is {provenance.value}; reported evidence needs official data")


def label_for(provenance: Provenance) -> str | None:
    """The label any screen must show next to data of this provenance."""
    return {Provenance.PLACEHOLDER: PLACEHOLDER_LABEL,
            Provenance.UNOFFICIAL_MAPPING: UNOFFICIAL_LABEL}.get(provenance)
