"""Phase 3: more subjects. The official English, maths, science and computing standards files
(no database), their import, the placeholder subjects, and a learning loop that keeps each
subject's checks, practice and focus apart."""

import json
import re
import uuid
from collections import defaultdict
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

import tests.test_learning_loop_service as loop_world
from app.modules.learning_loop.models import Assignment, Sitting
from app.modules.learning_loop.service import Refused
from app.modules.learning_loop.tracks import Track
from app.modules.learning_loop.windows import WindowKind
from app.modules.standards import models as sm
from app.modules.standards import subjects
from app.modules.standards.importer import StandardsImportError, import_data, import_file, validate
from app.modules.standards.provenance import Provenance
from app.modules.standards.service import SqlStandardsService
from app.modules.tenancy.scopes import Level
from tests.test_learning_loop_service import (  # noqa: F401  (world is a fixture)
    STANDARDS,
    T0,
    World,
    _diagnostic,
    _item,
    _sit,
    world,
)

CONTENT = Path(__file__).resolve().parents[2] / "content/standards"
OFFICIAL = {
    "english": ("qa-english-moehe-2018.json", r"^EN\.(KG|G\d\d)\.E?[LSRW]\d\.\d+$", "en", 350),
    "maths": ("qa-maths-moehe-2018.json", r"^MA\.(KG|G\d\d|G1[12][LS])\.\d\d\.\d\d$", "ar", 450),
    "science": ("qa-science-moehe-2018.json", r"^SC\.(G[BCP]|[BCP])(0K|\d\d)\d\dA?$", "en", 380),
    "computing": ("qa-computing-moehe-2018.json",
                  r"^CS\.G(1[0-2]|[1-9])[HST]?\.[A-Z]{2,3}\.[A-Z]{2,3}\.\d+$", "en", 220),
}
PLACEHOLDERS = {"qatar_history": "qa-qatar-history-placeholder.json"}


def _load(name: str) -> dict[str, Any]:
    return json.loads((CONTENT / name).read_text(encoding="utf-8"))  # type: ignore[no-any-return]


# ---- the files ------------------------------------------------------------------------------

@pytest.mark.parametrize("subject", sorted(OFFICIAL))
def test_official_files_cite_the_2018_source_and_flag_machine_wording(subject: str) -> None:
    name, code_re, language, minimum = OFFICIAL[subject]
    data = _load(name)
    validate(data)
    fw = data["framework"]
    assert data["provenance"] == Provenance.OFFICIAL
    assert data["source"]["url"].endswith(".pdf") and data["source"]["year"] == 2018
    assert len(data["source"]["text_copy_sha256"]) == 64
    assert fw["subject"] == subject and fw["code"] == subjects.get(subject).framework
    assert fw["language"] == language
    # Nothing is shown as official wording until someone proof-reads it against the PDF.
    assert fw["text_status"] == "machine_extracted"
    assert len(data["standards"]) >= minimum
    pattern = re.compile(code_re)
    for s in data["standards"]:
        assert pattern.match(s["code"]), s["code"]
        assert s["code"].startswith(subjects.get(subject).code_prefix)
        assert s[f"text_{language}"], s["code"]
        assert all(o["code"].startswith(s["code"] + ".") for o in s["outcomes"])


@pytest.mark.parametrize("subject", sorted(OFFICIAL))
def test_every_grade_is_present(subject: str) -> None:
    data = _load(OFFICIAL[subject][0])
    grades = {s["grade"] for s in data["standards"]}
    first = 1 if subject == "computing" else 0  # computing starts at Grade 1
    assert set(range(first, 13)) <= grades
    if subject in ("maths", "science", "computing"):
        streams = {s["stream"] for s in data["standards"] if s["grade"] >= 11}
        assert {"literary", "scientific"} <= streams


@pytest.mark.parametrize("subject", sorted(OFFICIAL))
def test_weights_and_prerequisites_are_rasikh_derived_and_sane(subject: str) -> None:
    data = _load(OFFICIAL[subject][0])
    total: dict[tuple[int, str | None], float] = defaultdict(float)
    for s in data["standards"]:
        assert s["weight"] is not None, s["code"]
        total[(s["grade"], s["stream"])] += s["weight"]
    for key, t in total.items():
        assert abs(t - 1) < 1e-3, (key, t)
    by_code = {s["code"]: s for s in data["standards"]}
    assert data["prerequisites"]
    for link in data["prerequisites"]:
        a, b = by_code[link["standard"]], by_code[link["prerequisite"]]
        assert b["grade"] < a["grade"]
        assert link["provenance"] == Provenance.UNOFFICIAL_MAPPING


def test_flagged_rows_stay_a_minority_except_where_the_source_is_garbled() -> None:
    # Science and computing print codes on every row; few rows need a first look.
    for subject in ("science", "computing"):
        st = _load(OFFICIAL[subject][0])["standards"]
        assert sum(1 for s in st if s["review"]) < len(st) * 0.1, subject


def test_official_curriculum_weights_are_kept() -> None:
    cs = _load(OFFICIAL["computing"][0])["framework"]["domain_weights"]
    for col, strands in cs.items():
        assert abs(sum(strands.values()) - 100) < 1e-6, col  # each grade column adds up to 100%
    assert cs["G1"]["PCT"] == 30 and cs["G12S"]["PR"] == 35
    ma = _load(OFFICIAL["maths"][0])["framework"]["domain_weights"]
    assert ma["4-6"] == {"number_algebra": 72, "geometry_measurement": 21, "data_statistics": 7}


@pytest.mark.parametrize("subject", sorted(PLACEHOLDERS))
def test_placeholder_subjects_have_no_drafted_standards(subject: str) -> None:
    data = _load(PLACEHOLDERS[subject])
    validate(data)
    assert data["provenance"] == Provenance.PLACEHOLDER
    assert data["standards"] == [] and data["framework"]["subject"] == subject
    assert subjects.get(subject).status is subjects.Status.AWAITING_OFFICIAL
    assert subject not in subjects.LOOP_SUBJECTS
    # A file that tried to add standards for these subjects is refused.
    data["domains"] = [{"code": "d", "name_ar": "م"}]
    data["strands"] = [{"band": "1-12", "number": 1, "domain": "d", "name_ar": "م"}]
    data["standards"] = [{"code": "IS.G01.01.01", "grade": 1, "band": "1-12", "strand": 1,
                          "number": 1, "text_ar": "نص"}]
    with pytest.raises(StandardsImportError):
        validate(data)


def test_every_registered_subject_has_a_file_and_a_framework_setting() -> None:
    from app.modules.policy import loader
    from app.modules.policy.registry import REGISTRY
    loader.load()
    files = {_load(f.name)["framework"]["code"] for f in CONTENT.glob("*.json")}
    for s in subjects.SUBJECTS.values():
        assert s.framework in files, s.code
        if s.in_loop:
            assert REGISTRY.get(s.framework_setting).default == s.framework


# ---- the database -----------------------------------------------------------------------------

def test_all_subject_files_import_and_reimport_unchanged(session: Session) -> None:
    svc = SqlStandardsService(session)
    for subject, (name, _, language, _) in OFFICIAL.items():
        first = import_file(session, CONTENT / name)
        assert first.changed and import_file(session, CONTENT / name).changed is False
        fw = svc.framework(first.framework_code)
        assert fw is not None and fw.subject == subject and fw.language == language
        assert fw.provenance is Provenance.OFFICIAL and fw.text_status == "machine_extracted"
    for name in PLACEHOLDERS.values():
        import_file(session, CONTENT / name)
    en = session.scalar(select(sm.Standard).where(sm.Standard.code == "EN.G05.R1.1"))
    assert en is not None and en.text_ar is None and en.text_en.startswith("Can ")
    n = session.scalar(select(func.count()).select_from(sm.Standard)
                       .join(sm.Framework, sm.Framework.id == sm.Standard.framework_id)
                       .where(sm.Framework.subject == "qatar_history"))
    assert n == 0
    tech = session.scalar(select(sm.Standard).where(sm.Standard.stream == "technical"))
    assert tech is not None and tech.code.startswith("CS.G1")


# ---- the loop, per subject ----------------------------------------------------------------

ENGLISH = {
    "provenance": "placeholder",
    "framework": {"code": "test-loop-english", "subject": "english", "language": "en",
                  "title_ar": "إطار تجريبي", "title_en": "Loop test English", "version": "0"},
    "domains": [{"code": "reading", "name_en": "Reading"}],
    "strands": [{"band": "KG-12", "number": 1, "domain": "reading", "name_en": "Main ideas"}],
    "competencies": [],
    "standards": [{"code": f"TE.G05.R1.{i}", "grade": 5, "band": "KG-12", "strand": 1,
                   "number": i, "text_en": f"Placeholder English standard {i}",
                   "competencies": [], "outcomes": []} for i in (1, 2)],
    "prerequisites": [],
}


def _english(session: Session, w: World) -> list[uuid.UUID]:
    import_data(session, ENGLISH, "loop-english")
    ids = list(session.scalars(select(sm.Standard.id).where(sm.Standard.code.like("TE.%"))
                               .order_by(sm.Standard.code)))
    std = SqlStandardsService(session)
    for sid in ids:
        for j in range(4):
            std.link_item(_item(session, f"english practice {j}"), [sid])
    return ids


def test_focus_is_kept_per_subject(world: World, session: Session) -> None:  # noqa: F811
    w = world
    en = _english(session, w)
    p = w.pupils[2]
    w.svc.set_focus(w.teacher, loop_world.CLASS, p, [en[0]], T0)  # the teacher picks English
    # An Arabic diagnostic still gets Rasikh's Arabic suggestions: the teacher's English choice
    # does not block them, and they do not replace the English focus.
    win = _diagnostic(w)
    a = w.svc.assign_check(w.teacher, loop_world.CLASS, win, opens_at=None, closes_at=None,
                           client_key="diag", now=T0)
    _sit(w, p, a.id, right=0, now=T0 + timedelta(hours=1))
    arabic = w.svc.my_focus(p, loop_world.CLASS, "arabic")
    english = w.svc.my_focus(p, loop_world.CLASS, "english")
    assert arabic and all(f.set_by == "rasikh" and f.subject == "arabic" for f in arabic)
    assert {f.standard_id for f in arabic} <= set(STANDARDS)
    assert [(f.standard_id, f.set_by) for f in english] == [(en[0], "teacher")]
    # Clearing one subject's focus needs the subject, and leaves the other alone.
    with pytest.raises(Refused):
        w.svc.set_focus(w.teacher, loop_world.CLASS, p, [], T0)
    assert w.svc.set_focus(w.teacher, loop_world.CLASS, p, [], T0, subject="english") == []
    assert w.svc.my_focus(p, loop_world.CLASS, "arabic")


def test_practice_and_focus_never_mix_subjects(world: World, session: Session) -> None:  # noqa: F811
    w = world
    en = _english(session, w)
    with pytest.raises(Refused):
        w.svc.assign_practice(w.teacher, loop_world.CLASS, [STANDARDS[0], en[0]], opens_at=T0,
                              closes_at=T0 + timedelta(days=1), client_key="mixed", now=T0)
    with pytest.raises(Refused):
        w.svc.set_focus(w.teacher, loop_world.CLASS, w.pupils[0], [STANDARDS[0], en[0]], T0)
    with pytest.raises(Refused):
        w.svc.set_focus(w.teacher, loop_world.CLASS, w.pupils[0], [en[0]], T0, subject="arabic")
    pa = w.svc.assign_practice(w.teacher, loop_world.CLASS, en, opens_at=T0,
                               closes_at=T0 + timedelta(days=1), client_key="en-practice",
                               now=T0)
    assert pa.subject == "english"
    s = w.svc.start(w.pupils[0], pa.id, T0 + timedelta(minutes=5), client_key="p1")
    assert s.subject == "english" and s.tier == "practice"
    with pytest.raises(Refused):  # Rasikh's own picks must be in the subject named
        w.svc.apply_rasikh_focus(loop_world.SCHOOL, w.pupils[0], "arabic",
                                 [(en[0], "review")], "test-v1", T0)


def test_checks_carry_their_window_subject(world: World, session: Session) -> None:  # noqa: F811
    w = world
    win = _diagnostic(w)
    a = w.svc.assign_check(w.teacher, loop_world.CLASS, win, opens_at=None, closes_at=None,
                           client_key="diag", now=T0)
    s = _sit(w, w.pupils[0], a.id, right=2, now=T0 + timedelta(hours=1))
    assert a.subject == "arabic" and s.subject == "arabic"
    assert session.scalar(select(Assignment.subject).where(Assignment.id == a.id)) == "arabic"
    assert session.scalar(select(Sitting.subject).where(Sitting.id == s.id)) == "arabic"
    assert w.svc.check_results_for(s.organisation_id, [w.pupils[0]], "english") == []
    assert w.svc.check_results_for(s.organisation_id, [w.pupils[0]], "arabic")


@pytest.mark.parametrize("subject", ["qatar_history", "history_of_art"])
def test_the_loop_refuses_subjects_without_official_standards(world: World,  # noqa: F811
                                                              subject: str) -> None:
    w = world
    with pytest.raises(Refused):
        w.svc.create_window(
            w.authority, level=Level.NATION, scope_id=loop_world.NATION, kind=WindowKind.DIAGNOSTIC,
            subject=subject, grade=5, opens_at=T0, closes_at=T0 + timedelta(days=14),
            supervised=True, locked=True, form_set_key="x", client_key=f"w-{subject}")
    with pytest.raises(Refused):
        w.svc.build_forms(f"{subject}-set", subject, 5, None, {}, {}, 1, Provenance.PLACEHOLDER)


def test_only_arabic_has_tracks(world: World) -> None:  # noqa: F811
    w = world
    with pytest.raises(Refused):
        w.svc.set_track(w.teacher, loop_world.CLASS, w.pupils[0], "english", Track.ADDITIONAL,
                        "English is an additional language", T0)


def test_the_loop_api_accepts_exactly_the_loop_subjects() -> None:
    from typing import get_args

    assert set(get_args(subjects.LoopSubject)) == set(subjects.LOOP_SUBJECTS)


def test_the_compulsory_subjects_say_which_ones_rasikh_covers() -> None:
    from app.modules.reports import domains
    rated = {s.code: s.in_rasikh for s in domains.load().subjects}
    assert rated == {c: subjects.get(c).in_loop for c in rated}


# ---- B2: Islamic education, SEC 2012 edition --------------------------------------------------

def test_islamic_education_is_the_official_2012_edition_flagged_for_review(
        session: Session) -> None:
    """Loaded from the latest official document found (SEC 2012, UNESDOC pf0000231885); the
    wording is machine-extracted and the edition in force must be confirmed with MoEHE."""
    data = _load("qa-islamic-moehe-2012.json")
    validate(data)
    fw = data["framework"]
    assert data["provenance"] == Provenance.OFFICIAL and data["source"]["year"] == 2012
    assert "pf0000231885" in data["source"]["url"] and len(data["source"]["text_copy_sha256"]) == 64
    assert "MoEHE" in data["source"]["notes"]  # confirm the edition in force
    assert fw["subject"] == "islamic" and fw["code"] == subjects.get("islamic").framework
    assert fw["text_status"] == "machine_extracted" and fw["language"] == "ar"
    pattern = re.compile(r"^IS\.(KG|G\d\d)\.\d\d\.\d\d$")
    assert len(data["standards"]) >= 340
    assert all(pattern.match(s["code"]) for s in data["standards"])
    assert sum(1 for s in data["standards"] if s.get("review")) >= 1  # proof-read these first
    assert all(p["provenance"] == "unofficial_mapping" for p in data["prerequisites"])
    first = import_file(session, CONTENT / "qa-islamic-moehe-2012.json")
    assert first.changed
    assert import_file(session, CONTENT / "qa-islamic-moehe-2012.json").changed is False
    assert subjects.get("islamic").in_loop


def test_every_mini_lesson_outline_has_words_in_both_languages() -> None:
    from pathlib import Path

    from app.modules.learner_intelligence.groups import OUTLINE
    for lang in ("en", "ar"):
        path = Path(__file__).parents[2] / "web" / "messages" / f"{lang}.json"
        words = json.loads(path.read_text(encoding="utf-8"))["rasikh"]["outline"]
        for key in set(OUTLINE.values()):
            first, *rest = key.removeprefix("profile.outline.").split("_")
            assert words[first + "".join(w.title() for w in rest)]


def test_no_islamic_standard_shows_a_verse_as_stray_letters() -> None:
    """The PDF's verse font comes out as Latin letters and signs. Such a run is taken out, never
    rebuilt: a wrong verse would be far worse than none (tools/clean_islamic_verses.py)."""
    data = json.loads((CONTENT / "qa-islamic-moehe-2012.json").read_text(encoding="utf-8"))
    texts = [t for s in data["standards"]
             for t in (s["text_ar"], *(o["text_ar"] for o in s["outcomes"]))]
    assert not [t for t in texts if re.search(r"[A-Za-z]", t)]
    assert sum("﴿…﴾" in t for t in texts) == 38
