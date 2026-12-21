"""Item 20: a live lesson scheduled for the class shows against the step whose lesson is
planned that school day; no join address is exposed (pupils join through B8 by id)."""

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from app.modules.pathways.service import PathwayService


class FakeLive:
    def __init__(self, rows: list[dict[str, Any]]) -> None:
        self.rows, self.asked = rows, []

    def scheduled(self, class_id: Any, start: datetime, end: datetime) -> list[dict[str, Any]]:
        self.asked.append((start, end))
        return self.rows


def _svc(live: FakeLive) -> PathwayService:
    return PathwayService(None, None, None, None, None, None, live)  # type: ignore[arg-type]


def test_live_lessons_attach_to_the_step_planned_that_day() -> None:
    sid, other = uuid4(), uuid4()
    meeting = {"meeting_id": str(uuid4()), "title": "Fractions live", "provider": "zoom",
               "starts_at": "2026-12-22T06:00:00+00:00", "ends_at": "2026-12-22T06:45:00+00:00"}
    mats = {sid: [{"kind": "lesson", "planned_for": "2026-12-22", "title": "Fractions"}],
            other: [{"kind": "lesson", "planned_for": "2026-12-23", "title": "Decimals"},
                    {"kind": "practice"}]}
    live = FakeLive([meeting])
    out = _svc(live)._with_live(uuid4(), mats, datetime(2026, 12, 21, 12, tzinfo=UTC))
    assert out[sid][0]["live"] == [meeting]
    assert out[other][0]["live"] == [] and "live" not in out[other][1]
    assert all("join_url" not in m for items in out.values() for i in items
               for m in i.get("live", []))


def test_past_lessons_do_not_look_up_live_lessons() -> None:
    live = FakeLive([])
    mats = {uuid4(): [{"kind": "lesson", "planned_for": "2026-12-01", "title": "Old"}]}
    out = _svc(live)._with_live(uuid4(), mats, datetime(2026, 12, 21, 12, tzinfo=UTC))
    assert out == mats and live.asked == []
