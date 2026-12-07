"""Arabic tracks: native speakers or Arabic as an additional language, on one standards map.

The school sets each pupil's track until a placement test exists, and every change records who,
when (server time) and why, so parents can be told. History is append-only.
"""

from enum import StrEnum

OFFERED = {"both": ("native", "additional"), "native": ("native",),
           "additional": ("additional",)}


class Track(StrEnum):
    NATIVE = "native"
    ADDITIONAL = "additional"


class TrackMethod(StrEnum):
    SCHOOL = "school"  # set by the school (today)
    PLACEMENT_TEST = "placement_test"  # once a partner placement test exists


class TrackRefused(ValueError):
    pass


def check_track(track: Track, offered_setting: str, reason: str) -> None:
    if track.value not in OFFERED[offered_setting]:
        raise TrackRefused(f"this school does not offer the {track.value} track")
    if not 5 <= len(reason.strip()) <= 300:
        raise TrackRefused("give a short reason (5 to 300 characters) parents can be told")
