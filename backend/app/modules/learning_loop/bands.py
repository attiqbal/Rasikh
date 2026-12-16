"""Attainment band profiles: the measurement profiles `loop.band_profile` chooses from.

A band describes how securely a pupil meets the standards it was measured on, against the
standard, not against other pupils (Singapore's Achievement Levels idea). Bands are numbered from
1 (most secure) to N. Cut-offs are on the share of scored answers that were correct, narrow at the
top and wide in the middle.

Every profile is versioned and its key is stored on every result (invariant 3). Profiles marked
placeholder may drive practice and demos but never reported evidence (`standards.provenance`).
"""

from dataclasses import dataclass

from app.modules.standards.provenance import Provenance


@dataclass(frozen=True)
class BandProfile:
    key: str  # stored on every result; a change of cut-offs is a new key
    provenance: Provenance
    # Lowest share correct for bands 1..N-1, best first; the last band takes everything below.
    cuts: tuple[float, ...]
    # Bands numbered above this are "below the minimum standard" and get a re-check.
    minimum_band: int
    # Bands numbered at or above this make a standard a focus candidate after a check.
    focus_from_band: int
    note: str

    def __post_init__(self) -> None:
        falling = list(self.cuts) == sorted(set(self.cuts), reverse=True)
        if not falling:
            raise ValueError(f"{self.key}: cut-offs must fall strictly from band 1 down")
        if not all(0 < c < 1 for c in self.cuts):
            raise ValueError(f"{self.key}: cut-offs are shares between 0 and 1")
        if not 1 <= self.minimum_band < self.bands or not 1 < self.focus_from_band <= self.bands:
            raise ValueError(f"{self.key}: minimum and focus bands must be real bands")

    @property
    def bands(self) -> int:
        return len(self.cuts) + 1

    def band(self, share: float) -> int:
        """The band for a share correct (0..1). Deterministic; no rounding of the share."""
        if not 0 <= share <= 1:
            raise ValueError("share must be between 0 and 1")
        for i, cut in enumerate(self.cuts):
            if share >= cut:
                return i + 1
        return self.bands

    def below_minimum(self, band: int) -> bool:
        return band > self.minimum_band


PLACEHOLDER_8 = BandProfile(
    key="placeholder-8-v1",  # gitleaks:allow (a profile name, not a secret)
    provenance=Provenance.PLACEHOLDER,
    cuts=(0.90, 0.85, 0.80, 0.75, 0.65, 0.45, 0.20),
    minimum_band=6,
    focus_from_band=5,
    note="Placeholder: eight bands, narrow at the top and wide in the middle, until a partner "
         "sets the real cut-offs.",
)

PROFILES: dict[str, BandProfile] = {p.key: p for p in (PLACEHOLDER_8,)}


def profile(key: str) -> BandProfile:
    try:
        return PROFILES[key]
    except KeyError:
        raise ValueError(f"unknown band profile {key}") from None
