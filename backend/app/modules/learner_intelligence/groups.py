"""Attention a teacher can actually give: class-level suggestions, optional small groups, and a
"needs a conversation" list. Method `groups-v1`; deterministic. Suggestions only: the teacher
approves, edits or dismisses each one, and nothing happens to a pupil automatically.

- Class level (always on, red-team default): a standard in the focus of at least CLASS_SHARE of
  the class becomes a whole-class mini-lesson suggestion.
- Small groups (setting `profile.small_groups`, off by default): pupils who share a focus
  standard not covered by a class-level suggestion, two to MAX_GROUP per group.
- Needs a conversation: a pupil whose focus standard has stayed below secure through STUCK_AFTER
  re-checks. Listed for the teacher, never acted on by Rasikh, and worded about the work.

Every suggestion carries a 10-minute mini-lesson outline key (by the focus reason) and suggests a
short re-check afterwards. Pupils are listed by id in a fixed order, never by result.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from uuid import UUID

METHOD_VERSION = "groups-v1"
CLASS_SHARE = 0.4
MIN_GROUP, MAX_GROUP = 2, 6
STUCK_AFTER = 2
OUTLINE = {  # i18n keys of the mini-lesson outlines (WS5 renders them)
    "below_minimum": "profile.outline.reteach",
    "not_yet_secure": "profile.outline.guided_practice",
    "prerequisite": "profile.outline.bridge_from_prerequisite",
    "review": "profile.outline.quick_review",
    "teacher": "profile.outline.guided_practice",
}


@dataclass(frozen=True)
class Suggestion:
    kind: str  # "class" or "small_group"
    standard_id: UUID
    pupils: tuple[UUID, ...]
    outline: str
    recheck_after: bool = True
    method_version: str = METHOD_VERSION


def suggest(focus: Mapping[UUID, Sequence[tuple[UUID, str]]], roster_size: int, *,
            small_groups: bool) -> list[Suggestion]:
    """`focus`: pupil -> their focus (standard, reason) list."""
    by_std: dict[UUID, list[UUID]] = {}
    reasons: dict[UUID, dict[str, int]] = {}
    for pupil, fs in focus.items():
        for sid, reason in fs:
            by_std.setdefault(sid, []).append(pupil)
            r = reasons.setdefault(sid, {})
            r[reason] = r.get(reason, 0) + 1
    out: list[Suggestion] = []
    whole_class: set[UUID] = set()
    for sid in sorted(by_std, key=str):
        if roster_size and len(by_std[sid]) >= CLASS_SHARE * roster_size:
            whole_class.add(sid)
            out.append(Suggestion("class", sid, tuple(sorted(by_std[sid], key=str)),
                                  OUTLINE[_main(reasons[sid])]))
    if not small_groups:
        return out
    placed: set[UUID] = set()
    # Each pupil joins at most one small group: their first focus standard that has a partner.
    firsts: dict[UUID, list[UUID]] = {}
    for pupil in sorted(focus, key=str):
        for sid, _ in focus[pupil]:
            if sid not in whole_class and len(by_std[sid]) >= MIN_GROUP:
                firsts.setdefault(sid, []).append(pupil)
                break
    for sid in sorted(firsts, key=str):
        pupils = [p for p in firsts[sid] if p not in placed]
        if len(pupils) < MIN_GROUP:
            continue
        parts = -(-len(pupils) // MAX_GROUP)
        for i in range(parts):
            g = tuple(pupils[i::parts])
            placed.update(g)
            out.append(Suggestion("small_group", sid, g, OUTLINE[_main(reasons[sid])]))
    return out


def _main(r: Mapping[str, int]) -> str:
    return min(r, key=lambda k: (-r[k], k))


def needs_conversation(rechecks: Mapping[UUID, Mapping[UUID, Sequence[bool]]],
                       focus: Mapping[UUID, Sequence[tuple[UUID, str]]]) -> list[UUID]:
    """Pupils with a focus standard that stayed not secure through STUCK_AFTER re-checks in a
    row. `rechecks`: pupil -> standard -> secure? per re-check, oldest first."""
    out = []
    for pupil in sorted(focus, key=str):
        hist = rechecks.get(pupil, {})
        for sid, _ in focus[pupil]:
            last = list(hist.get(sid, ()))[-STUCK_AFTER:]
            if len(last) == STUCK_AFTER and not any(last):
                out.append(pupil)
                break
    return out
