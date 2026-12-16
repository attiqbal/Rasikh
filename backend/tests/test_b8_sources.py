"""B8's timetable and lesson sources read B1's real timetable and B2's planned lessons: the slots
of a class on a day (Qatar time, week A/B of a two-week cycle) and only the pupil text of
published lessons released to the class."""
import uuid
from datetime import UTC, date, datetime, time

from app.modules.continuity import ports as cports
from app.modules.contracts.standards_tags import StandardTag
from app.modules.lessons import continuity_source as lsrc
from app.modules.lessons.models import ClassPlan, Lesson, LessonVersion
from app.modules.lessons.service import TAG_KIND
from app.modules.timetable import continuity_source as tsrc
from app.modules.timetable.models import Allocation, Period, Slot, Subject
from tests.test_b8_service import World, world  # noqa: F401  (fixture)

SUN, MON = date(2026, 12, 20), date(2026, 12, 21)  # ISO week 51 (odd): week A
TAG = StandardTag(uuid.UUID(int=42), "AR.G03.01")


def _timetable(w: World) -> tuple[uuid.UUID, uuid.UUID]:
    db, org = w.db, w.school
    subj = Subject(organisation_id=org, code="ARB", name="Arabic", standards_subject="arabic")
    db.add(subj)
    db.flush()
    alloc = Allocation(organisation_id=org, class_id=w.g3, subject_id=subj.id,
                       teacher_id=w.teacher, periods_per_week=5, created_by=w.admin)
    p1 = Period(organisation_id=org, academic_year="2026-2027", weekday=7, seq=1, label="P1",
                starts_at=time(7, 30), ends_at=time(8, 15), kind="lesson")
    p2 = Period(organisation_id=org, academic_year="2026-2027", weekday=7, seq=2, label="P2",
                starts_at=time(8, 20), ends_at=time(9, 5), kind="lesson")
    db.add_all([alloc, p1, p2])
    db.flush()
    a = Slot(organisation_id=org, academic_year="2026-2027", period_id=p1.id,
             allocation_id=alloc.id, class_id=w.g3, teacher_id=w.teacher, week="A",
             created_by=w.admin)
    b = Slot(organisation_id=org, academic_year="2026-2027", period_id=p2.id,
             allocation_id=alloc.id, class_id=w.g3, teacher_id=w.teacher, week="B",
             created_by=w.admin)
    db.add_all([a, b])
    db.flush()
    return a.id, b.id


def _lesson(w: World, slot: uuid.UUID | None, *, released: bool = True,
            status: str = "published") -> LessonVersion:
    db, now = w.db, datetime(2026, 12, 15, tzinfo=UTC)
    les = Lesson(organisation_id=w.school, subject="arabic", grade=3, owner_id=w.teacher,
                 latest_version=1, published_version=1 if status == "published" else None,
                 client_key=uuid.uuid4().hex)
    db.add(les)
    db.flush()
    v = LessonVersion(
        organisation_id=w.school, lesson_id=les.id, number=1, status=status,
        template="free-v1", title="الجملة الاسمية", language="both",
        sections=[{"code": "plan", "pupil_text": {"ar": "اقرأ الفقرة.", "en": "Read the text."},
                   "teacher_notes": {"ar": "سرّي للمعلم"}}],
        created_by=w.teacher, updated_at=now,
        published_by=w.teacher if status == "published" else None,
        published_at=now if status == "published" else None)
    db.add(v)
    db.flush()
    db.add(ClassPlan(organisation_id=w.school, class_id=w.g3, lesson_id=les.id,
                     version_id=v.id, planned_for=SUN, slot_ref=slot,
                     released_to_pupils=released, client_key=uuid.uuid4().hex,
                     created_by=w.teacher, updated_at=now))
    db.flush()
    w.tags.tags[(TAG_KIND, v.id)] = [TAG]
    return v


def test_slots_come_from_the_real_timetable_in_qatar_time(world: World) -> None:  # noqa: F811
    w = world
    a, _ = _timetable(w)
    _lesson(w, a)
    slots = tsrc.SOURCE.slots_for(w.db, w.g3, SUN)
    assert [s.slot_ref for s in slots] == [str(a)]  # week A only (odd ISO week)
    s = slots[0]
    assert s.starts_at == datetime(2026, 12, 20, 4, 30, tzinfo=UTC)  # 07:30 Doha
    assert s.subject == "arabic" and s.teacher_id == w.teacher and s.tags == (TAG,)
    assert tsrc.SOURCE.slots_for(w.db, w.g3, MON) == []  # no periods on Monday
    assert tsrc.cycle_week(date(2026, 12, 27)) == "B"
    assert tsrc.SOURCE.slots_for(w.db, uuid.uuid4(), SUN) == []


def test_packs_get_pupil_text_only_from_released_published_lessons(world: World) -> None:  # noqa: F811
    w = world
    v = _lesson(w, None)
    _lesson(w, None, released=False)
    _lesson(w, None, status="draft")
    got = lsrc.SOURCE.lessons_for(w.db, w.g3, SUN, MON)
    assert len(got) == 1 and got[0].title == v.title and got[0].tags == (TAG,)
    bodies = [(s.language, s.body, s.heading_en) for s in got[0].sections]
    assert bodies == [("ar", "اقرأ الفقرة.", "Lesson plan"),
                      ("en", "Read the text.", "Lesson plan")]
    assert "سرّي" not in repr(got)  # teacher notes never reach a pack


def test_ports_default_to_the_real_sources() -> None:
    slot = cports.TIMETABLE
    assert slot._default == "app.modules.timetable.continuity_source:SOURCE"
    assert cports.LESSONS._default == "app.modules.lessons.continuity_source:SOURCE"
