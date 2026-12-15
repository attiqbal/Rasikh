"""Timetable solver, method `solver-v1`: deterministic code that places every allocation's
remaining lessons in a clash-free week, in well under a second for a school.

No AI and no randomness: the same school and allocations always give the same timetable, so a
leader can preview, adjust by hand and solve again. Lessons already in the timetable are kept
as they are (a leader's hand-placed lessons win). Week A/B lessons count as busy for both weeks,
so the solver never creates a half clash.

How it places lessons:
1. Demand: each allocation needs `periods_per_week` lessons, less those already placed.
2. Order: the hardest first: teachers and classes with the most lessons to place, then by id.
   Lessons are dealt one at a time across allocations, so no class is left with only the
   leftovers.
3. Choice: the free lesson period (class and teacher both free) that keeps the subject spread over
   the week (fewest lessons of this allocation that day, then of this class that day), earliest
   in the day first.
4. Repair: when nothing is free, it tries to move one lesson the solver placed for the same
   teacher to another free period, then uses the freed period.
Whatever still cannot be placed is reported, never forced.
"""

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field
from uuid import UUID

METHOD = "solver-v1"


@dataclass(frozen=True)
class P:
    id: UUID
    weekday: int
    seq: int


@dataclass(frozen=True)
class Need:
    allocation_id: UUID
    class_id: UUID
    teacher_id: UUID
    lessons: int  # still to place


@dataclass
class Result:
    placed: list[tuple[UUID, UUID]] = field(default_factory=list)  # (allocation, period)
    unplaced: dict[UUID, int] = field(default_factory=dict)  # allocation -> lessons left
    method: str = METHOD


def solve(periods: Sequence[P], needs: Sequence[Need],
          busy: Sequence[tuple[UUID, UUID]], day_order: Sequence[int]) -> Result:
    """`busy`: (period id, class or teacher id) pairs already taken by lessons in the timetable.
    `day_order`: the school days in teaching order (e.g. Sunday first)."""
    rank = {d: i for i, d in enumerate(day_order)}
    order = sorted((p for p in periods if p.weekday in rank),
                   key=lambda p: (rank[p.weekday], p.seq, str(p.id)))
    taken: set[tuple[UUID, UUID]] = set(busy)
    per_day_alloc: dict[tuple[UUID, int], int] = defaultdict(int)
    per_day_class: dict[tuple[UUID, int], int] = defaultdict(int)
    by_id = {p.id: p for p in order}
    mine: list[tuple[Need, UUID]] = []  # lessons the solver placed (may move in repair)

    teacher_load: dict[UUID, int] = defaultdict(int)
    class_load: dict[UUID, int] = defaultdict(int)
    for n in needs:
        teacher_load[n.teacher_id] += n.lessons
        class_load[n.class_id] += n.lessons
    queue = sorted((n for n in needs if n.lessons > 0),
                   key=lambda n: (-teacher_load[n.teacher_id], -class_load[n.class_id],
                                  str(n.allocation_id)))
    left = {n.allocation_id: n.lessons for n in queue}

    def free(n: Need, p: P) -> bool:
        return (p.id, n.class_id) not in taken and (p.id, n.teacher_id) not in taken

    def put(n: Need, p: P) -> None:
        taken.add((p.id, n.class_id))
        taken.add((p.id, n.teacher_id))
        per_day_alloc[(n.allocation_id, p.weekday)] += 1
        per_day_class[(n.class_id, p.weekday)] += 1
        mine.append((n, p.id))

    def unput(n: Need, pid: UUID) -> None:
        p = by_id[pid]
        taken.discard((pid, n.class_id))
        taken.discard((pid, n.teacher_id))
        per_day_alloc[(n.allocation_id, p.weekday)] -= 1
        per_day_class[(n.class_id, p.weekday)] -= 1
        mine.remove((n, pid))

    def best(n: Need) -> P | None:
        options = [p for p in order if free(n, p)]
        if not options:
            return None
        return min(options, key=lambda p: (per_day_alloc[(n.allocation_id, p.weekday)],
                                           per_day_class[(n.class_id, p.weekday)],
                                           rank[p.weekday], p.seq))

    def repair(n: Need) -> P | None:
        for p in order:
            if (p.id, n.class_id) in taken:
                continue
            blocker = next(((m, pid) for m, pid in mine
                            if pid == p.id and m.teacher_id == n.teacher_id), None)
            if blocker is None:
                continue
            m, pid = blocker
            unput(m, pid)
            alt = next((q for q in order if q.id != p.id and free(m, q)), None)
            if alt is not None and free(n, p):
                put(m, alt)
                return p
            put(m, by_id[pid])  # undo
        return None

    progress = True
    while progress:
        progress = False
        for n in queue:
            if left[n.allocation_id] <= 0:
                continue
            p = best(n) or repair(n)
            if p is None:
                continue
            put(n, p)
            left[n.allocation_id] -= 1
            progress = True

    result = Result()
    result.placed = sorted(((n.allocation_id, pid) for n, pid in mine),
                           key=lambda x: (rank[by_id[x[1]].weekday], by_id[x[1]].seq,
                                          str(x[0])))
    result.unplaced = {a: k for a, k in left.items() if k > 0}
    return result
