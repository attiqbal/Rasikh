"""Parallel diagnostic forms (versioned, invariant 3).

A diagnostic is built as two parallel forms, A and B, from the same standards: each standard's
non-anchor items are split between them, and anchor items appear on both (and across years), so
results compare. A pupil gets one form, in a shuffled order seeded by the pupil and the window, so
neighbours see different orders and a retry shows the same order. Half the class sits each
form. A re-check uses the form the pupil did not take, cut down to their focus standards.
"""

import hashlib
import random
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from uuid import UUID

FORMS_VERSION = "parallel-forms-v1"
MAX_DIAGNOSTIC_ITEMS = 30  # principle 2: checks stay short
MAX_RECHECK_ITEMS = 12


class NotEnoughItems(ValueError):
    pass


@dataclass(frozen=True)
class FormItem:
    question_version_id: UUID
    standard_id: UUID
    is_anchor: bool = False


@dataclass(frozen=True)
class ParallelForms:
    a: tuple[FormItem, ...]
    b: tuple[FormItem, ...]
    version: str = FORMS_VERSION


def _seed(*parts: object) -> int:
    return int.from_bytes(hashlib.sha256("|".join(map(str, parts)).encode()).digest()[:8], "big")


def build_parallel(pool: Mapping[UUID, Sequence[UUID]], anchors: Mapping[UUID, Sequence[UUID]],
                   per_standard: int, seed: str) -> ParallelForms:
    """`pool` maps standard -> non-anchor item ids; `anchors` maps standard -> anchor item ids.
    Each form gets `per_standard` items per standard, anchors included."""
    a: list[FormItem] = []
    b: list[FormItem] = []
    for sid in sorted(set(pool) | set(anchors), key=str):
        anc = list(dict.fromkeys(anchors.get(sid, ())))[:per_standard]
        need = per_standard - len(anc)
        items = [q for q in dict.fromkeys(pool.get(sid, ())) if q not in anc]
        if len(items) < 2 * need:
            raise NotEnoughItems(f"standard {sid} needs {2 * need} non-anchor items, has "
                                 f"{len(items)}")
        random.Random(_seed(seed, sid)).shuffle(items)  # noqa: S311 (layout, not security)
        a += [FormItem(q, sid, True) for q in anc] + [FormItem(q, sid) for q in items[:need]]
        b += [FormItem(q, sid, True) for q in anc] + [FormItem(q, sid)
                                                       for q in items[need:2 * need]]
    if len(a) > MAX_DIAGNOSTIC_ITEMS:
        raise ValueError(f"a diagnostic form has at most {MAX_DIAGNOSTIC_ITEMS} items")
    return ParallelForms(tuple(a), tuple(b))


def form_label_for(pupil_id: UUID, window_id: UUID, roster: Sequence[UUID]) -> str:
    """Which parallel form a pupil sits in a window: half the class each (alternating through
    the roster in a fixed order, flipped per window), stable on retry. A pupil missing from the
    roster falls back to a hash."""
    ordered = sorted(roster, key=str)
    flip = _seed(window_id) % 2
    pos = ordered.index(pupil_id) if pupil_id in ordered else _seed(pupil_id, window_id)
    return "A" if (pos + flip) % 2 == 0 else "B"


def other(label: str) -> str:
    return {"A": "B", "B": "A"}[label]


def order_for(items: Sequence[FormItem], pupil_id: UUID, window_id: UUID) -> list[FormItem]:
    out = list(items)
    random.Random(_seed("order", pupil_id, window_id)).shuffle(out)  # noqa: S311
    return out


def recheck_items(form: Sequence[FormItem], focus: Sequence[UUID]) -> list[FormItem]:
    """The items of `form` on the pupil's focus standards, anchors first, capped."""
    wanted = set(focus)
    picked = [i for i in form if i.standard_id in wanted]
    picked.sort(key=lambda i: (not i.is_anchor, focus.index(i.standard_id)))
    return picked[:MAX_RECHECK_ITEMS]
