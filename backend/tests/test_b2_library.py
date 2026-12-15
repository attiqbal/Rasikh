# ruff: noqa: F811  (fixtures are imported)
"""B2 resource library against the database.

Done when: folders are the school's, a class's or a teacher's own, each seen only by the right
people; resources are tagged to standards and cross-cutting tags; content changes make immutable
versions; files go only through B0's file store; search finds Arabic with or without short
vowels and alef forms, and English; pupils see only resources made visible to their class.
"""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.orm import Session

import tests.test_learner_profile_service as base
from app.modules.contracts.files import FileScope
from app.modules.library import search
from app.modules.library.models import ResourceVersion
from app.modules.library.service import Forbidden, NotFound, Refused, Upload
from app.modules.tenancy.scopes import Level
from tests.b2_support import B2, b2  # noqa: F401
from tests.test_learner_profile_service import _set, world  # noqa: F401

NOW = datetime(2026, 9, 7, 7, 0, tzinfo=UTC)
PDF = Upload("ورقة عمل.pdf", "application/pdf", b"%PDF-1.7 test")


def _folders(b: B2) -> tuple[uuid.UUID, uuid.UUID, uuid.UUID]:
    lib, w = b.library, b.w
    school = lib.create_folder(w.teacher, base.SCHOOL, scope="school", name="الرياضيات",
                               client_key="f-school")
    klass = lib.create_folder(w.teacher, base.SCHOOL, scope="class", class_id=base.CLASS,
                              name="5A", client_key="f-class")
    mine = lib.create_folder(w.teacher, base.SCHOOL, scope="personal", name="Mine",
                             client_key="f-mine")
    return school.id, klass.id, mine.id


def test_folders_are_seen_only_by_the_right_people(b2: B2) -> None:
    lib, w = b2.library, b2.w
    school, klass, mine = _folders(b2)
    assert lib.create_folder(w.teacher, base.SCHOOL, scope="school", name="x",
                             client_key="f-school").id == school  # idempotent
    seen = {f.id for f in lib.folders(w.teacher, base.SCHOOL)}
    assert seen == {school, klass, mine}
    # A colleague with no class sees the school folder only; a leader also sees class folders;
    # nobody but the owner sees a personal folder.
    assert {f.id for f in lib.folders(b2.colleague, base.SCHOOL)} == {school}
    assert {f.id for f in lib.folders(b2.leader, base.SCHOOL)} == {school, klass}
    with pytest.raises(Forbidden):
        lib.folders(w.outsider, base.SCHOOL)  # another school's admin
    with pytest.raises(Forbidden):  # not staff of the class
        lib.create_folder(b2.colleague, base.SCHOOL, scope="class", class_id=base.CLASS,
                          name="x", client_key="f-x")
    with pytest.raises(Refused):  # a sub-folder stays in its parent's space
        lib.create_folder(w.teacher, base.SCHOOL, scope="school", name="sub", parent_id=mine,
                          client_key="f-sub")
    with pytest.raises(NotFound):
        lib.readable_folder(b2.colleague, mine)


def test_resources_are_versioned_tagged_and_files_go_through_b0(b2: B2) -> None:
    lib, w = b2.library, b2.w
    school, klass, _ = _folders(b2)
    r = lib.add_resource(w.teacher, klass, kind="file", title="ورقة عمل الكسور", language="ar",
                         client_key="r-1", now=NOW, standard_ids=w.standards[:2],
                         cross_tag_codes=["numeracy", "ai_engaging"], file=PDF, subject="maths",
                         grade_min=4, grade_max=6)
    assert lib.add_resource(w.teacher, klass, kind="file", title="again", language="ar",
                            client_key="r-1", now=NOW, file=PDF).id == r.id  # idempotent
    stored = next(iter(b2.files.files.values()))
    assert stored.purpose == "b2.resource" and stored.scope is FileScope.CLASS
    assert stored.organisation_id == base.SCHOOL and stored.pupil_id is None
    assert set(lib.standard_ids([r.id])[r.id]) == set(w.standards[:2])
    assert b2.tags.tags[("b2.resource", r.id)][1] == base.SCHOOL
    assert r.cross_tags == ["numeracy", "ai_engaging"]
    v1 = lib.open(w.teacher, r.id)
    assert v1["kind"] == "file" and v1["version"] == 1 and v1["url"].startswith("https://")
    v2 = lib.add_version(w.teacher, r.id, client_key="v-2", now=NOW, note="fixed typo",
                         file=Upload("ورقة عمل.pdf", "application/pdf", b"%PDF-1.7 v2"))
    assert v2.number == 2 and r.latest_version == 2
    assert next(f for f in b2.files.files.values() if f.id == v2.file_id).replaces == \
        lib.version(r.id, 1).file_id
    assert lib.open(w.teacher, r.id, 1)["version"] == 1  # old versions stay readable
    with pytest.raises(Refused):
        lib.add_resource(w.teacher, klass, kind="link", title="x", language="en",
                         client_key="r-2", now=NOW, url="http://insecure.example.com")
    with pytest.raises(Refused):
        lib.add_resource(w.teacher, klass, kind="file", title="x", language="en",
                         client_key="r-3", now=NOW,
                         file=Upload("a.exe", "application/x-msdownload", b"MZ"))
    with pytest.raises(Refused):
        lib.add_resource(w.teacher, klass, kind="text", title="x", language="en",
                         client_key="r-4", now=NOW, body="hi", cross_tag_codes=["iq_score"])
    with pytest.raises(Refused):
        lib.add_resource(w.teacher, school, kind="text", title="x", language="en",
                         client_key="r-5", now=NOW, body="hi", pupil_visible=True)
    with pytest.raises(Refused):
        lib.add_resource(w.teacher, klass, kind="text", title="x", language="en",
                         client_key="r-6", now=NOW, body="hi", standard_ids=[uuid.uuid4()])


def test_only_the_author_or_a_leader_changes_a_school_resource(b2: B2) -> None:
    lib, w = b2.library, b2.w
    school, _, _ = _folders(b2)
    r = lib.add_resource(w.teacher, school, kind="link", title="PhET fractions", language="en",
                         client_key="l-1", now=NOW, url="https://phet.colorado.edu/en/sims")
    with pytest.raises(Forbidden):
        lib.update_details(b2.colleague, r.id, title="mine now", language="en", now=NOW)
    lib.update_details(b2.leader, r.id, title="PhET: fractions", language="en", now=NOW)
    lib.archive(w.teacher, r.id, NOW)
    assert lib.search(w.teacher, base.SCHOOL, "fractions") == []
    with pytest.raises(Refused):
        lib.add_version(w.teacher, r.id, client_key="l-2", now=NOW, url="https://x.example")


@pytest.mark.parametrize(("stored", "query"), [
    ("مَدْرَسَةُ الكُسُور", "مدرسه"),  # short vowels, ta marbuta
    ("أسئلة الإملاء", "اسئله"),  # alef with hamza
    ("الكسور العشرية", "كسور"),  # the article
    ("Fractions worksheet", "fraction"),  # English stemming and prefix
    ("الصف ٥", "5"),  # Arabic-Indic digits
])
def test_search_finds_arabic_and_english(b2: B2, stored: str, query: str) -> None:
    lib, w = b2.library, b2.w
    school, _, _ = _folders(b2)
    r = lib.add_resource(w.teacher, school, kind="text", title=stored, language="both",
                         client_key=f"s-{uuid.uuid4().hex[:8]}", now=NOW, body="—")
    lib.add_resource(w.teacher, school, kind="text", title="شيء آخر تماماً", language="ar",
                     client_key=f"s-{uuid.uuid4().hex[:8]}", now=NOW, body="—")
    assert [x.id for x in lib.search(w.teacher, base.SCHOOL, query)] == [r.id]


def test_search_respects_folders_filters_and_tags(b2: B2) -> None:
    lib, w = b2.library, b2.w
    school, klass, mine = _folders(b2)
    a = lib.add_resource(w.teacher, mine, kind="text", title="private notes", language="en",
                         client_key="p-1", now=NOW, body="x", grade_min=5, grade_max=5)
    c = lib.add_resource(w.teacher, klass, kind="text", title="class notes", language="en",
                         client_key="p-2", now=NOW, body="x", standard_ids=[w.standards[0]],
                         cross_tag_codes=["critical_thinking"])
    assert {r.id for r in lib.search(w.teacher, base.SCHOOL, "notes")} == {a.id, c.id}
    assert lib.search(b2.colleague, base.SCHOOL, "notes") == []
    assert [r.id for r in lib.search(w.teacher, base.SCHOOL,
                                     standard_id=w.standards[0])] == [c.id]
    assert [r.id for r in lib.search(w.teacher, base.SCHOOL,
                                     cross_tag="critical_thinking")] == [c.id]
    assert [r.id for r in lib.search(w.teacher, base.SCHOOL, "notes", grade=7)] == [c.id]
    assert search.query_words("  أَلْ ") == ["ال"]


def test_pupils_see_only_visible_class_resources(b2: B2) -> None:
    lib, w = b2.library, b2.w
    school, klass, _ = _folders(b2)
    shown = lib.add_resource(w.teacher, klass, kind="text", title="اقرأ", language="ar",
                             client_key="v-1", now=NOW, body="نص للطلاب", pupil_visible=True)
    lib.add_resource(w.teacher, klass, kind="text", title="ملاحظات المعلم", language="ar",
                     client_key="v-2", now=NOW, body="خاص")
    hidden_school = lib.add_resource(w.teacher, school, kind="text", title="x", language="ar",
                                     client_key="v-3", now=NOW, body="x")
    me = w.pupils[0]
    assert [r.id for r in lib.class_resources_for_pupil(me, base.CLASS)] == [shown.id]
    assert lib.open_for_pupil(me, base.CLASS, shown.id)["body"] == "نص للطلاب"
    with pytest.raises(NotFound):
        lib.open_for_pupil(me, base.CLASS, hidden_school.id)
    with pytest.raises(Forbidden):  # not on that class's roster
        lib.class_resources_for_pupil(me, b2.other_class)
    _set(w, "library.pupils_see_resources", Level.CLASS, base.CLASS, False)
    assert lib.class_resources_for_pupil(me, base.CLASS) == []


def test_moving_out_of_a_class_folder_hides_it_from_pupils(b2: B2) -> None:
    lib, w = b2.library, b2.w
    school, klass, _ = _folders(b2)
    r = lib.add_resource(w.teacher, klass, kind="text", title="x", language="ar",
                         client_key="m-1", now=NOW, body="x", pupil_visible=True)
    lib.move(w.teacher, r.id, school, NOW + timedelta(minutes=1))
    assert r.pupil_visible is False


def test_a_version_holds_exactly_one_kind_of_content(b2: B2, session: Session) -> None:
    lib, w = b2.library, b2.w
    _, klass, _ = _folders(b2)
    r = lib.add_resource(w.teacher, klass, kind="text", title="x", language="ar",
                         client_key="k-1", now=NOW, body="x")
    session.add(ResourceVersion(organisation_id=base.SCHOOL, resource_id=r.id, number=9,
                                client_key="k-9", body="a", url="https://a.example"))
    with pytest.raises(Exception):  # noqa: B017
        session.flush()
    session.rollback()


def test_erasing_a_teacher_keeps_the_schools_work(b2: B2) -> None:
    """PDPPL: a teacher's account erase clears their name; lessons and resources stay."""
    from app.modules.contracts.privacy import entry_for
    from app.modules.library.models import Folder, Resource

    w, lib = b2.w, b2.library
    mine = lib.create_folder(w.teacher, base.SCHOOL, scope="personal", name="ملفاتي",
                             client_key="pf-erase")
    r = lib.add_resource(w.teacher, mine.id, kind="text", title="ملاحظة", language="ar",
                         client_key="r-erase", now=NOW, body="نص")
    for table in ("library_folders", "library_resources", "library_resource_versions",
                  "lessons_lessons", "lessons_versions", "lessons_class_plans"):
        entry = entry_for(table)
        assert entry is not None and entry.keyed_by == "user"
    entry = entry_for("library_folders")
    assert entry is not None and entry.export_fn and entry.erase_fn
    assert any(row["name"] == "ملفاتي" for row in entry.export_fn(b2.db, w.teacher))
    entry.erase_fn(b2.db, w.teacher)
    res = entry_for("library_resources")
    assert res is not None and res.erase_fn
    res.erase_fn(b2.db, w.teacher)
    b2.db.expire_all()
    f, kept = b2.db.get(Folder, mine.id), b2.db.get(Resource, r.id)
    assert f is not None and f.owner_id is None and f.archived_at is not None
    assert kept is not None and kept.created_by is None
