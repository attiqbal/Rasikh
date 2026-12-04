"""Assemble a mock form from the question bank.

A form has, per section, a Module 1 (broad mix) and an easier and a harder Module 2. Question
counts and minutes come from `content/sat/blueprint/test_structure.json` (spec cb-2026-10-30).
Two unscored pretest slots per module are marked at random after the third question (the real
placement is not public). A question-adaptive exam (GMAT) gets one module per section holding a
pool of questions across the bands; the exam engine serves them one at a time (`adaptive.py`).
A form is `fully_reviewed` only when every item is approved or published; until then its
results are never turned into score estimates.
"""

import json
import math
import random
from collections import Counter
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings
from app.modules.assessment.models import ExamForm, FormItem, FormModule, FormRouting
from app.modules.curriculum import exams
from app.modules.question_bank import service as qb
from app.modules.question_bank.models import Question, QuestionVersion
from app.modules.scoring import gmat_flow, routing

STRUCTURE = exams.content_dir("sat") / "blueprint/test_structure.json"
# Share of easy / medium / hard questions in each kind of module.
MIX = {"standard": (0.30, 0.40, 0.30), "easier": (0.55, 0.45, 0.0), "harder": (0.0, 0.45, 0.55)}
# Question-adaptive pool per section, as a share of the section's question count per band. A run
# of right answers climbs to band 7 within four questions, so the hard share is the largest that
# the bank can feed; when a band runs out the engine serves the nearest band (adaptive.py).
POOL_SHARE = {"easy": 0.4, "medium": 0.6, "hard": 0.5}


class NotEnoughQuestions(Exception):
    pass


class UnsupportedFormat(Exception):
    """The exam's adaptivity is not supported by the form builder."""


def is_linear(spec: dict[str, Any]) -> bool:
    """A non-adaptive exam made of timed sessions (CFA): no Module 2, no routing."""
    return spec.get("adaptive") is False and "sessions" in spec


def session_sections(spec: dict[str, Any]) -> list[str]:
    return [f"session_{s['session']}" for s in spec["sessions"]]


def structure(exam: str = exams.DEFAULT_EXAM) -> dict[str, Any]:
    path = exams.content_dir(exam) / "blueprint/test_structure.json"
    return json.loads(path.read_text())  # type: ignore[no-any-return]


def _modules_of(sec: dict[str, Any]) -> list[tuple[int, int, int]]:
    """(module number, questions, seconds) of a section: SAT modules or GRE parts."""
    if "parts" in sec:
        return [(p["part"], p["questions"], p["minutes"] * 60) for p in sec["parts"]]
    if "questions_per_module" in sec:
        n, secs = sec["questions_per_module"], sec["minutes_per_module"] * 60
        return [(1, n, secs), (2, n, secs)]
    if "questions" in sec and "minutes" in sec:  # one timed section (GMAT)
        return [(1, sec["questions"], sec["minutes"] * 60)]
    return []  # a section with no questions, such as GRE Analytical Writing


def _split(total: int, shares: tuple[float, float, float]) -> dict[str, int]:
    easy, medium = round(total * shares[0]), round(total * shares[1])
    hard = total - easy - medium
    if shares[2] == 0:
        medium, hard = total - easy, 0
    return {"easy": easy, "medium": medium, "hard": hard}


def is_question_adaptive(exam: str) -> bool:
    adaptive = structure(exam).get("adaptive")
    return isinstance(adaptive, dict) and adaptive.get("type") == "question_level"


def pool_sizes(questions: int) -> dict[str, int]:
    return {b: math.ceil(questions * share) for b, share in POOL_SHARE.items()}


def assemble_form(db: Session, settings: Settings, key: str, rng: random.Random,
                  exclude_questions: set[str] | None = None,
                  exam: str = exams.DEFAULT_EXAM) -> ExamForm:
    """A form for `exam`: Module (or part) 1 and an easier and a harder part 2 per section, or
    one adaptive pool per section for a question-adaptive exam."""
    spec = structure(exam)
    if is_linear(spec):
        return assemble_linear_form(db, settings, key, rng, spec, exclude_questions, exam)
    adaptive = is_question_adaptive(exam)
    if adaptive and exam != "gmat":
        raise UnsupportedFormat(exam)  # only the GMAT policy (gmat-route-v1) exists
    if adaptive:
        return _assemble_pool_form(db, settings, key, rng, spec, set(exclude_questions or ()))
    taken = set(exclude_questions or ())
    plan: list[tuple[str, int, str, list[QuestionVersion], int]] = []
    for sec in spec["sections"]:
        for module_no, count, seconds in _modules_of(sec):
            for variant in (("standard",) if module_no == 1 else ("easier", "harder")):
                wanted = _split(count, MIX[variant])
                versions = qb.pick_for_form(db, settings, sec["section"], wanted, taken, rng,
                                            exam=exam, domain_shares=sec.get("domain_shares"))
                if len(versions) < count:
                    raise NotEnoughQuestions(f"{sec['section']} module {module_no} {variant}")
                plan.append((sec["section"], module_no, variant, versions, seconds))
    form = ExamForm(key=key, exam_code=exam, spec_version=spec["spec_version"], status="draft",
                    fully_reviewed=all(not qb.is_unreviewed(v) for p in plan for v in p[3]))
    db.add(form)
    db.flush()
    # "v0" marks a policy Examutor wrote itself where the exam body publishes no cut (GRE). It is a
    # stored version label, so it is documented rather than renamed.
    policy = routing.ROUTING_POLICY_VERSION if exam == "sat" else f"{exam}-route-v0"
    for section, module_no, variant, versions, seconds in plan:
        module = FormModule(form_id=form.id, section=section, module_no=module_no,
                            variant=variant, allowed_seconds=seconds)
        db.add(module)
        db.flush()
        # Two unscored slots per SAT module (real placement not public). Other exams have none
        # until their pretest rules are confirmed.
        pretest = set(rng.sample(range(4, len(versions) + 1), 2)) if exam == "sat" else set()
        for pos, qv in enumerate(versions, start=1):
            db.add(FormItem(form_module_id=module.id, position=pos, question_version_id=qv.id,
                            is_pretest=pos in pretest))
        if module_no == 1:
            scored = len(versions) - len(pretest)
            db.add(FormRouting(
                form_id=form.id, section=section, routing_policy_version=policy,
                cut_raw=routing.cut_for(scored),
                inputs={"scored_items": scored, "fraction": routing.CUT_FRACTION}))
    db.flush()
    return form


def mix_problems(db: Session, form: ExamForm, tolerance: int = 2) -> list[str]:
    """Where a stored form's domain mix strays from the blueprint's shares (empty: it follows).

    Only exams whose structure lists `domain_shares` are checked. A module may differ from its
    exact quota by `tolerance` questions, because a thin band can move a question to a
    neighbouring domain. Forms built before the blueprint mix existed fail this check, so they
    are never handed out again.
    """
    spec = structure(form.exam_code)
    shares = {s["section"]: s["domain_shares"] for s in spec.get("sections", [])
              if s.get("domain_shares")}
    if not shares:
        return []
    rows = db.execute(
        select(FormModule.section, FormModule.id, Question.domain)
        .join(FormItem, FormItem.form_module_id == FormModule.id)
        .join(QuestionVersion, QuestionVersion.id == FormItem.question_version_id)
        .join(Question, Question.id == QuestionVersion.question_id)
        .where(FormModule.form_id == form.id)).all()
    modules: dict[tuple[str, Any], Counter[str]] = {}
    for section, module_id, domain in rows:
        if section in shares:
            modules.setdefault((section, module_id), Counter())[domain] += 1
    problems: list[str] = []
    for (section, _mid), have in modules.items():
        total = sum(have.values())
        weight = sum(shares[section].values())
        for domain, share in shares[section].items():
            want = total * share / weight
            if abs(have[domain] - want) > tolerance + 0.5:
                problems.append(f"{section}: {domain} has {have[domain]} of {total}, "
                                f"blueprint is about {want:.0f}")
    return problems


def form_questions(db: Session, form: ExamForm) -> set[str]:
    """Ids of every question a form holds."""
    return set(db.scalars(
        select(QuestionVersion.question_id)
        .join(FormItem, FormItem.question_version_id == QuestionVersion.id)
        .join(FormModule, FormModule.id == FormItem.form_module_id)
        .where(FormModule.form_id == form.id)))


def assemble_linear_form(db: Session, settings: Settings, key: str, rng: random.Random,
                         spec: dict[str, Any], exclude_questions: set[str] | None,
                         exam: str) -> ExamForm:
    """A form for a non-adaptive exam: one module per session, topic counts from mock_forms.json.

    The counts are Examutor's own typical blueprint (the midpoint of each official weight range).
    Level I picks single questions; Level II picks whole item sets (a vignette plus four
    questions that stay together). Every session is one timed module with free navigation.
    """
    plan = json.loads((exams.content_dir(exam) / "blueprint/mock_forms.json").read_text())
    blueprint = plan["forms"][0]
    taken = set(exclude_questions or ())
    built: list[tuple[str, int, list[QuestionVersion]]] = []
    for sess in blueprint["sessions"]:
        section = f"session_{sess['session']}"
        if "essay_set_topics" in sess:
            # Level III's constructed-response half needs the essay marker wired into the exam
            # engine, which does not exist yet: say so cleanly instead of failing on a missing key.
            raise UnsupportedFormat(f"{exam}: constructed-response sessions are not served yet")
        picked: list[list[QuestionVersion]] = []
        if "topic_counts" in sess:  # single questions
            for topic, count in sess["topic_counts"].items():
                got = qb.pick_for_form(db, settings, topic, {"medium": count}, taken, rng,
                                       exam=exam)
                if len(got) < count:
                    raise NotEnoughQuestions(f"{exam} {topic}: {len(got)} of {count}")
                picked += [[q] for q in got]
        else:  # item sets
            for topic, count in sess["topic_sets"].items():
                sets = qb.pick_sets_for_form(db, settings, topic, count, taken, rng, exam=exam)
                if len(sets) < count:
                    raise NotEnoughQuestions(f"{exam} {topic}: {len(sets)} of {count} sets")
                picked += sets
        rng.shuffle(picked)  # topics are mixed inside a session; item sets stay whole
        built.append((section, sess["minutes"] * 60, [q for group in picked for q in group]))
    form = ExamForm(key=key, exam_code=exam, spec_version=spec["spec_version"], status="draft",
                    fully_reviewed=all(not qb.is_unreviewed(v) for _, _, vs in built for v in vs))
    db.add(form)
    db.flush()
    policy = f"{exam}-linear-v0"
    for section, seconds, versions in built:
        module = FormModule(form_id=form.id, section=section, module_no=1, variant="standard",
                            allowed_seconds=seconds)
        db.add(module)
        db.flush()
        for pos, qv in enumerate(versions, start=1):
            db.add(FormItem(form_module_id=module.id, position=pos, question_version_id=qv.id,
                            is_pretest=False))
        db.add(FormRouting(form_id=form.id, section=section, routing_policy_version=policy,
                           cut_raw=0, inputs={"adaptive": False}))
    db.flush()
    return form


def _assemble_pool_form(db: Session, settings: Settings, key: str, rng: random.Random,
                        spec: dict[str, Any], taken: set[str]) -> ExamForm:
    """GMAT: per section one module whose items are a pool across bands. Positions are a
    shuffled order, which the engine uses to break ties deterministically."""
    exam = "gmat"
    plan: list[tuple[str, list[QuestionVersion], int, int]] = []
    for sec in spec["sections"]:
        for _no, count, seconds in _modules_of(sec):
            wanted = pool_sizes(count)
            versions = qb.pick_for_form(db, settings, sec["section"], wanted, taken, rng,
                                        exam=exam, balance_domains=True)
            if len(versions) < count:
                raise NotEnoughQuestions(f"{sec['section']} pool")
            plan.append((sec["section"], versions, seconds, count))
    form = ExamForm(key=key, exam_code=exam, spec_version=spec["spec_version"], status="draft",
                    fully_reviewed=all(not qb.is_unreviewed(v) for p in plan for v in p[1]))
    db.add(form)
    db.flush()
    for section, versions, seconds, count in plan:
        module = FormModule(form_id=form.id, section=section, module_no=1, variant="standard",
                            allowed_seconds=seconds)
        db.add(module)
        db.flush()
        for pos, qv in enumerate(versions, start=1):
            db.add(FormItem(form_module_id=module.id, position=pos, question_version_id=qv.id,
                            is_pretest=False))
        db.add(FormRouting(
            form_id=form.id, section=section,
            routing_policy_version=gmat_flow.GMAT_ROUTING_VERSION, cut_raw=0,
            inputs={"questions": count, "pool": len(versions),
                    "start_band": gmat_flow.START_BAND, "pool_share": POOL_SHARE}))
    db.flush()
    return form
