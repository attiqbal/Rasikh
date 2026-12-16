"""The pathway catalogue (content/readiness/pathways.json): the General Secondary Certificate's
tracks, published university and scholarship entry bars with their sources, pathways (STEM and
others) and bridge routes.

Rules:
- An entry bar or bridge marked `verified: false` (for example QU's maths placement, whose rules
  were not found) is shown to staff only, labelled "not confirmed", and never to pupils or
  parents as a requirement.
- Which school subjects matter for a pathway, and which tracks usually lead to it, are Rasikh's
  own mapping (unofficial_mapping) until a partner confirms them.
- Pathways are never filtered by a pupil's results: every pupil sees every pathway.
"""

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.modules.standards import subjects

PATH = Path(__file__).resolve().parents[4] / "content" / "readiness" / "pathways.json"
SUBJECT_MAPPING = "unofficial_mapping"
NOT_CONFIRMED = "Not confirmed: staff only, never shown to pupils or parents as a requirement."
STREAM_OF_TRACK = {"scientific": "scientific", "humanities": "literary",
                   "technological": "technical"}
TRACK_OF_STREAM = {v: k for k, v in STREAM_OF_TRACK.items()}


class CatalogueError(ValueError):
    pass


@dataclass(frozen=True)
class Catalogue:
    raw: dict[str, Any]

    @property
    def bars(self) -> dict[str, dict[str, Any]]:
        return {b["id"]: b for b in self.raw["entry_bars"]}

    @property
    def pathways(self) -> list[dict[str, Any]]:
        return list(self.raw["pathways"])

    def pathway(self, pathway_id: str) -> dict[str, Any] | None:
        return next((p for p in self.raw["pathways"] if p["id"] == pathway_id), None)

    def view(self, *, audience: str, show_bars: bool = True) -> dict[str, Any]:
        """The catalogue as one audience may see it. Pupils, parents and the public get
        confirmed rows only; staff also get unconfirmed rows, labelled."""
        staff = audience == "staff"
        bars = [dict(b, label=None if b["verified"] else NOT_CONFIRMED)
                for b in self.raw["entry_bars"] if b["verified"] or staff]
        shown = {b["id"] for b in bars}
        return {
            "as_of": self.raw["as_of"],
            "certificate": {
                "name_en": self.raw["certificate"]["name_en"],
                "name_ar": self.raw["certificate"]["name_ar"],
                "tracks": self.raw["certificate"]["tracks"],
                "facts": [f for f in self.raw["certificate"]["facts"]
                          if f["verified"] or staff],
            },
            "entry_bars": bars if show_bars else [],
            "pathways": [dict(p, entry_bars=[b for b in p["entry_bars"]
                                             if show_bars and b in shown],
                              subject_mapping=SUBJECT_MAPPING) for p in self.raw["pathways"]],
            "bridges": [b for b in self.raw["bridges"] if b["verified"] or staff],
            "track_choice_note_en": self.raw["track_choice_note_en"],
            "track_choice_note_ar": self.raw["track_choice_note_ar"],
            "guidance_only": True,
        }


def validate(raw: dict[str, Any]) -> None:
    bars = {b["id"] for b in raw["entry_bars"]}
    tracks = {t["id"] for t in raw["certificate"]["tracks"]}
    pathway_ids = {p["id"] for p in raw["pathways"]}
    if {t["stream"] for t in raw["certificate"]["tracks"]} != set(STREAM_OF_TRACK.values()):
        raise CatalogueError("certificate tracks must map onto the standards streams")
    for b in raw["entry_bars"]:
        if b["verified"] and not (b.get("source") and b.get("url")):
            raise CatalogueError(f"{b['id']}: a confirmed bar needs its source and link")
        avg = b.get("min_school_average")
        if avg is not None and not 0 < avg <= 100:
            raise CatalogueError(f"{b['id']}: a school average is a percentage")
    for p in raw["pathways"]:
        if not set(p["entry_bars"]) <= bars:
            raise CatalogueError(f"{p['id']}: unknown entry bar")
        if not set(p["tracks"]) <= tracks or not p["tracks"]:
            raise CatalogueError(f"{p['id']}: unknown track")
        for s in p["subjects"]:
            subjects.get(s)
    for br in raw["bridges"]:
        if not set(br["opens"]) <= pathway_ids or not set(br["from_tracks"]) <= tracks:
            raise CatalogueError(f"{br['id']}: unknown pathway or track")


@lru_cache(maxsize=1)
def catalogue() -> Catalogue:
    raw = json.loads(PATH.read_text(encoding="utf-8"))
    validate(raw)
    return Catalogue(raw)
