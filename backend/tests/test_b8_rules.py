"""B8 pure rules: reconcile-v1 (attendance proposals) and pack-v1 (printable offline packs),
plus the registry checks for B8's settings, tables and import contracts. No database."""

import uuid
from datetime import UTC, date, datetime, timedelta

import app.models  # noqa: F401  (registers every table, classification and privacy hook)
from app.modules.continuity import packs
from app.modules.continuity.ports import LessonContent, LessonSection
from app.modules.continuity.service import school_days
from app.modules.contracts.privacy import classification_of, entry_for
from app.modules.contracts.standards_tags import StandardTag
from app.modules.meetings import reconcile as rec
from app.modules.meetings.provider import ParticipantRecord
from app.modules.policy import loader
from app.modules.policy.registry import REGISTRY

T0 = datetime(2026, 12, 20, 6, 0, tzinfo=UTC)
A, B, C, D = (uuid.uuid4() for _ in range(4))
ROSTER = {A: "Fatima A.", B: "Fatima K.", C: "عمر ب.", D: "Yousef S."}


def person(name: str, minutes: int, email: str | None = None) -> ParticipantRecord:
    return ParticipantRecord(external_participant_id=name, joined_at=T0,
                             left_at=T0 + timedelta(minutes=minutes), seconds=minutes * 60,
                             display_name=name, email=email)


def test_reconcile_matches_first_name_and_initial_and_never_guesses() -> None:
    lines = rec.reconcile(ROSTER, clicked=[D], records=[
        person("Fatima Ahmed", 35), person("Fatima", 30), person("عُمَر بن خالد", 20),
        person("Ms Noor", 40, email="noor@school.example.com"), person("Guest 1", 3)],
        lesson_minutes=40, host_accounts=["NOOR@school.example.com"])
    by = {ln.pupil_id: ln for ln in lines if ln.pupil_id}
    assert by[A].present and by[A].minutes == 35 and by[A].sources == ["provider"]
    assert not by[B].present and by[B].minutes == 0  # "Fatima" alone fits two pupils
    assert by[C].present  # Arabic short vowels ignored
    assert by[D].present and by[D].sources == ["click"]  # clicked through, no provider row
    unmatched = [ln for ln in lines if ln.pupil_id is None]
    assert [u.label for u in unmatched] == ["Fatima", "Guest 1"]  # the host is left out
    assert unmatched[0].present and not unmatched[1].present
    assert rec.VERSION == "reconcile-v1"


def test_reconcile_short_lessons_lower_the_bar() -> None:
    assert rec.present_threshold(40) == 10 and rec.present_threshold(12) == 6
    lines = rec.reconcile({A: "Fatima A."}, [], [person("Fatima A", 7)], lesson_minutes=12)
    assert lines[0].present


def lesson(day: date, title: str, lang: str = "ar") -> LessonContent:
    fw = uuid.UUID(int=7)
    return LessonContent(
        lesson_ref=title, class_id=uuid.uuid4(), day=day, subject="arabic", title=title,
        language=lang, tags=(StandardTag(fw, "AR.G03.01"),),
        sections=(LessonSection("مراجعة", "Review", "<script>alert(1)</script> اقرأ", lang),))


def test_pack_is_self_contained_escaped_rtl_and_tagged() -> None:
    p = packs.render("3B", date(2026, 12, 20), date(2026, 12, 21), "both",
                     [lesson(date(2026, 12, 21), "Second"), lesson(date(2026, 12, 20), "First"),
                      lesson(date(2026, 12, 20), "Maths", "en")])
    html = p.html.decode()
    assert html.startswith('<!DOCTYPE html><html lang="ar" dir="rtl">')
    assert "<script" not in html and "&lt;script&gt;" in html
    assert "src=" not in html and "http" not in html.replace("width=device-width", "")
    assert html.index("First") < html.index("Second")  # by day
    assert 'lang="en" dir="ltr"' in html and "@media print" in html
    assert p.lesson_count == 3 and p.tags == (f"{uuid.UUID(int=7)}:AR.G03.01",)
    assert "Lesson pack" in html and "حزمة دروس" in html


def test_qatar_school_week_skips_friday_and_saturday() -> None:
    days = school_days(date(2026, 12, 17), date(2026, 12, 21))  # Thu to Mon
    assert [d.isoformat() for d in days] == ["2026-12-17", "2026-12-20", "2026-12-21"]


def test_b8_settings_are_registered_with_safe_defaults() -> None:
    loader.load()
    d = {s.key: s for s in REGISTRY if s.owner == "B8"}
    assert d["meetings.cloud_recording_permitted"].default is False
    assert d["meetings.cloud_recording_enabled"].requires == "meetings.cloud_recording_permitted"
    assert d["meetings.attendance_reconciliation"].default is False
    assert d["continuity.default_provider"].default == "none"
    assert d["continuity.live_minutes_per_day_kg_3"].default == 60


def test_every_b8_table_is_classified_and_pupil_tables_are_in_privacy_export() -> None:
    tables = ["meetings_connections", "meetings_host_accounts", "meetings_meetings",
              "meetings_join_clicks", "meetings_attendance", "continuity_closures",
              "continuity_remote_sessions", "continuity_reach_checks",
              "continuity_welfare_flags", "continuity_lesson_packs", "continuity_pack_work"]
    for t in tables:
        assert classification_of(t) is not None, t
    for t in ("meetings_join_clicks", "meetings_attendance", "continuity_reach_checks",
              "continuity_welfare_flags", "continuity_pack_work"):
        e = entry_for(t)
        assert e is not None and e.pupil_column == "pupil_id", t
    assert entry_for("continuity_pack_work").erase_fn is not None  # type: ignore[union-attr]


def test_b8_routes_are_mounted() -> None:
    from app.main import app

    paths = set(app.openapi()["paths"])
    for p in ("/api/v1/continuity/packs/{pack_id}/work",
              "/api/v1/continuity/packs/{pack_id}/work/{pupil_id}",
              "/api/v1/continuity/schools/{org_id}/closures",
              "/api/v1/meetings/classes/{class_id}/meetings"):
        assert p in paths, p
