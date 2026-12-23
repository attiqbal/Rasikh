"""Readiness service (WS6): the only way other modules and the API use readiness.

Rules this service keeps (each has a test):
- Guidance comes from supervised check results only (WS4 `check_results_for`); practice never
  counts, and a practice result reaching the method raises.
- Never a prediction: no percentage, score or estimate of a certificate result, and a pupil's
  guidance is never compared with a university bar. Bars are sourced information beside it.
- No pupil sees another pupil's data; parents see their own child's guidance only when the school
  turns `readiness.parents_see` on. Teachers see their class by pupil id, never ranked.
- Every pupil sees every pathway: pathways and bridges are never filtered by results, and Rasikh
  never says a track or pathway is closed to a pupil. The school records the track the pupil and
  family chose; Rasikh never assigns one.
- Unconfirmed rows of the catalogue (for example QU maths placement) reach staff only.
- readiness-v1 is versioned and stored with every result; storing is idempotent per evidence.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.learning_loop import bands
from app.modules.learning_loop.service import (
    Forbidden,
    LearningLoopService,
    NotFound,
    Refused,
)
from app.modules.policy import loader
from app.modules.policy.registry import REGISTRY
from app.modules.policy.resolve import resolve
from app.modules.policy.stamp import effective
from app.modules.policy.store import ScopeChain, SettingStore
from app.modules.readiness import method
from app.modules.readiness.models import Interest, Review, StreamChange
from app.modules.readiness.pathways import TRACK_OF_STREAM, catalogue
from app.modules.readiness.ports import Directory, StandardsScope
from app.modules.schools.service import SchoolClass
from app.modules.standards import subjects
from app.modules.standards.provenance import Provenance
from app.modules.tenancy.memberships import Role
from app.modules.tenancy.query import scoped
from app.modules.tenancy.scopes import Level

STAFF = (Role.TEACHER, Role.SCHOOL_LEADER, Role.SCHOOL_ADMIN)
STREAMS = ("literary", "scientific", "technical")
SECONDARY_FROM = 10  # tracks start in Grade 10
STEM_SUBJECTS = ("maths", "science", "computing")
MAX_INTERESTS = 5
FINGERPRINT_KEYS = ("loop.band_profile", "loop.focus_standards_per_pupil")

NOTE_EN = ("Guidance from your supervised checks on the Grade 11 and 12 standards of your track. "
           "It shows which standards are secure and what to work on next. It is not a "
           "prediction of your certificate result.")
NOTE_AR = ("إرشاد مبني على اختباراتك الخاضعة للإشراف في معايير الصفين الحادي عشر والثاني عشر "
           "لمسارك. يبيّن المعايير المتقنة وما تعمل عليه بعد ذلك، وليس توقعًا لنتيجتك في "
           "الشهادة.")
PLACEHOLDER_NOTE = ("Built partly on placeholder data (band profile or standards). Fine for "
                    "trying Rasikh; not real guidance until official data is loaded.")
NO_STREAM_NOTE = ("No track recorded yet, so only the standards common to every track are "
                  "covered. Ask the school to record the pupil's track.")
GUIDANCE_TEXT = {
    method.Guidance.NOT_ENOUGH_EVIDENCE: "Not enough checked yet to say. Ask your teacher "
                                         "about a short check on the standards not covered.",
    method.Guidance.SECURE_SO_FAR: "Every standard checked so far is secure.",
    method.Guidance.MOSTLY_SECURE: "Most standards checked so far are secure; a few need work.",
    method.Guidance.NEEDS_SUPPORT: "Several standards checked so far need more work. Your "
                                   "teacher can plan support with you.",
}


@dataclass
class ReadinessService:
    db: Session
    directory: Directory
    settings_store: SettingStore
    loop: LearningLoopService
    standards: StandardsScope

    # ---- authorisation (invariant 7) -------------------------------------------------------

    def _class(self, class_id: UUID) -> SchoolClass:
        c = self.directory.school_class(class_id)
        if c is None:
            raise NotFound("class")
        return c

    def _require_staff(self, actor_id: UUID, class_id: UUID) -> SchoolClass:
        c = self._class(class_id)
        for m in self.directory.memberships_for(actor_id):
            if m.organisation_id != c.organisation_id or m.role not in STAFF:
                continue
            if m.scope_level is Level.SCHOOL or (m.scope_level is Level.CLASS
                                                 and m.scope_id == class_id):
                return c
        raise Forbidden("not staff for this class")

    def _require_pupil(self, pupil_id: UUID, class_id: UUID) -> SchoolClass:
        c = self._class(class_id)
        if pupil_id not in set(self.directory.pupils_in(class_id)):
            raise Forbidden("not a pupil in this class")
        return c

    # ---- settings --------------------------------------------------------------------------

    def _setting(self, key: str, chain: ScopeChain) -> bool | int | str:
        return self.loop.setting(key, chain)

    def _int(self, key: str, chain: ScopeChain) -> int:
        v = self._setting(key, chain)
        if not isinstance(v, int) or isinstance(v, bool):
            raise TypeError(f"{key} is not a whole number")
        return v

    def _fingerprint(self, chain: ScopeChain) -> str:
        loader.load()
        keys = [d.key for d in REGISTRY
                if d.key.startswith("readiness.") or d.key in FINGERPRINT_KEYS
                or (d.key.startswith("standards.") and d.key.endswith("_framework"))]
        return effective(resolve(k, self.settings_store.records(k, chain))
                         for k in keys).fingerprint

    def _profile(self, chain: ScopeChain) -> bands.BandProfile:
        return bands.profile(str(self._setting("loop.band_profile", chain)))

    def _grades(self, grade: int, chain: ScopeChain) -> list[int]:
        start = self._int("readiness.from_grade", chain)
        return [g for g in range(max(start, SECONDARY_FROM), 13) if g <= grade]

    def _open_for(self, c: SchoolClass, chain: ScopeChain) -> None:
        if self._setting("readiness.enabled", chain) is not True:
            raise Refused("readiness guidance is switched off for this school")
        if not self._grades(c.grade, chain):
            raise Refused(f"readiness guidance starts in grade "
                          f"{self._int('readiness.from_grade', chain)}")

    # ---- tracks (streams) ------------------------------------------------------------------

    def record_stream(self, actor_id: UUID, class_id: UUID, pupil_id: UUID, stream: str,
                      reason: str, now: datetime) -> str:
        """Staff record the track the pupil and family chose (Grade 10 onward). Append-only;
        recording the same track again is a no-op (idempotent)."""
        c = self._require_staff(actor_id, class_id)
        self._require_pupil(pupil_id, class_id)
        if c.grade < SECONDARY_FROM:
            raise Refused("tracks start in grade 10")
        if stream not in STREAMS:
            raise Refused(f"track must be one of {', '.join(STREAMS)}")
        if not 5 <= len(reason.strip()) <= 300:
            raise Refused("give a short reason (5 to 300 characters), e.g. 'family's choice "
                          "at enrolment'")
        if self.current_stream(c.organisation_id, pupil_id) == stream:
            return stream
        self.db.add(StreamChange(organisation_id=c.organisation_id, pupil_id=pupil_id,
                                 stream=stream, reason=reason.strip(), set_by=actor_id,
                                 set_at=now))
        self.db.flush()
        return stream

    def tracks(self, actor_id: UUID, class_id: UUID) -> list[dict[str, Any]]:
        """Staff: every pupil's recorded track, or none yet (Grade 10 onward)."""
        c = self._require_staff(actor_id, class_id)
        if c.grade < SECONDARY_FROM:
            raise Refused("tracks start in grade 10")
        return [{"pupil_id": str(p), "track": TRACK_OF_STREAM.get(st) if (
            st := self.current_stream(c.organisation_id, p)) else None}
            for p in sorted(self.directory.pupils_in(class_id), key=str)]

    def current_stream(self, organisation_id: UUID, pupil_id: UUID) -> str | None:
        row = self.db.scalar(scoped(
            select(StreamChange).where(StreamChange.pupil_id == pupil_id)
            .order_by(StreamChange.set_at.desc(), StreamChange.id.desc()).limit(1),
            StreamChange.organisation_id, {organisation_id}))
        return row.stream if row else None

    # ---- interests -------------------------------------------------------------------------

    def set_interests(self, pupil_id: UUID, class_id: UUID, pathway_ids: Sequence[str],
                      now: datetime) -> list[str]:
        """The pupil's own choice of pathways to read about (at most five). Replaces the set;
        repeating the same call changes nothing (idempotent). Only the pupil sets these."""
        c = self._require_pupil(pupil_id, class_id)
        wanted = list(dict.fromkeys(pathway_ids))
        if len(wanted) > MAX_INTERESTS:
            raise Refused(f"choose at most {MAX_INTERESTS} pathways")
        cat = catalogue()
        unknown = [p for p in wanted if cat.pathway(p) is None]
        if unknown:
            raise Refused(f"unknown pathway {unknown[0]}")
        have = {i.pathway_id: i for i in self._interests(c.organisation_id, pupil_id)}
        for pid, row in have.items():
            if pid not in wanted:
                self.db.delete(row)
        for pid in wanted:
            if pid not in have:
                self.db.add(Interest(organisation_id=c.organisation_id, pupil_id=pupil_id,
                                     pathway_id=pid, chosen_at=now))
        self.db.flush()
        return sorted(wanted)

    def _interests(self, org: UUID, pupil_id: UUID) -> list[Interest]:
        return list(self.db.scalars(scoped(
            select(Interest).where(Interest.pupil_id == pupil_id).order_by(Interest.pathway_id),
            Interest.organisation_id, {org})))

    # ---- readiness-v1 ----------------------------------------------------------------------

    def _framework(self, subject: str, chain: ScopeChain) -> str:
        s = subjects.get(subject)
        return str(self._setting(s.framework_setting, chain))

    def _assess(self, c: SchoolClass, chain: ScopeChain, pupil_ids: Sequence[UUID],
                now: datetime) -> dict[UUID, list[method.SubjectReadiness]]:
        profile = self._profile(chain)
        grades = self._grades(c.grade, chain)
        min_pct = self._int("readiness.min_checked_percent", chain)
        steps = self._int("loop.focus_standards_per_pupil", chain)
        fingerprint = self._fingerprint(chain)
        streams = {p: self.current_stream(c.organisation_id, p) for p in pupil_ids}
        out: dict[UUID, list[method.SubjectReadiness]] = {p: [] for p in pupil_ids}
        for subject in subjects.LOOP_SUBJECTS:
            fw = self._framework(subject, chain)
            results = self.loop.check_results_for(c.organisation_id, pupil_ids, subject)
            scopes: dict[str | None, list[method.ScopeStandard]] = {}
            for p in pupil_ids:
                st = streams[p]
                if st not in scopes:
                    scopes[st] = [s for g in grades for s in self.standards.in_scope(fw, g, st)]
                if not scopes[st]:
                    continue
                mine = [method.Checked(r.standard_id, r.sitting_id, r.ended_at, r.tier, r.band,
                                       r.below_minimum, r.low_n, r.profile_key)
                        for r in results if r.pupil_id == p]
                res = method.assess(subject, grades, st, scopes[st], mine, profile,
                                    min_checked_percent=min_pct, next_step_count=steps)
                self._store(c, p, res, fingerprint, now)
                out[p].append(res)
        return out

    def _store(self, c: SchoolClass, pupil_id: UUID, r: method.SubjectReadiness,
               fingerprint: str, now: datetime) -> None:
        exists = self.db.scalar(scoped(
            select(Review.id).where(Review.pupil_id == pupil_id, Review.subject == r.subject,
                                    Review.method_version == r.method_version,
                                    Review.evidence_key == r.evidence_key),
            Review.organisation_id, {c.organisation_id}))
        if exists is not None:
            return
        self.db.add(Review(
            organisation_id=c.organisation_id, pupil_id=pupil_id, subject=r.subject,
            grade=c.grade, stream=r.stream, grades=list(r.grades), counts=r.counts,
            guidance=r.guidance.value, next_steps=list(r.next_steps),
            standards=[{"standard_id": str(s.standard_id), "code": s.code, "grade": s.grade,
                        "status": s.status.value, "band": s.band} for s in r.standards],
            method_version=r.method_version, profile_keys=list(r.profile_keys),
            settings_fingerprint=fingerprint, evidence_key=r.evidence_key, computed_at=now))
        self.db.flush()

    def _placeholder(self, chain: ScopeChain, profile: bands.BandProfile) -> str | None:
        if profile.provenance is not Provenance.OFFICIAL:
            return PLACEHOLDER_NOTE
        for subject in subjects.LOOP_SUBJECTS:
            if self.standards.provenance(self._framework(subject, chain)) not in (
                    None, Provenance.OFFICIAL):
                return PLACEHOLDER_NOTE
        return None

    @staticmethod
    def _subject_view(r: method.SubjectReadiness, detail: bool) -> dict[str, Any]:
        s = subjects.get(r.subject)
        out: dict[str, Any] = {
            "subject": r.subject, "name_en": s.name_en, "name_ar": s.name_ar,
            "grades": list(r.grades), "standards_in_scope": len(r.standards),
            "counts": r.counts, "guidance": r.guidance.value,
            "guidance_text": GUIDANCE_TEXT[r.guidance], "next_steps": list(r.next_steps),
            "method_version": r.method_version,
        }
        if detail:
            out["standards"] = [{"code": x.code, "grade": x.grade, "status": x.status.value,
                                 "checked_at": x.checked_at.isoformat() if x.checked_at else None}
                                for x in r.standards]
        return out

    # ---- views -----------------------------------------------------------------------------

    def pupil_view(self, pupil_id: UUID, class_id: UUID, now: datetime) -> dict[str, Any]:
        c = self._require_pupil(pupil_id, class_id)
        return self._own_view(c, pupil_id, "pupil", now)

    def parent_view(self, parent_id: UUID, pupil_id: UUID, class_id: UUID,
                    now: datetime) -> dict[str, Any]:
        c = self._require_pupil(pupil_id, class_id)
        if not self.directory.is_parent_of(parent_id, pupil_id):
            raise Forbidden("not this pupil's parent")
        if self._setting("readiness.parents_see", self.directory.scope_chain(c.id)) is not True:
            raise Forbidden("this school has not shared readiness guidance with parents")
        return self._own_view(c, pupil_id, "parent", now)

    def _own_view(self, c: SchoolClass, pupil_id: UUID, audience: str,
                  now: datetime) -> dict[str, Any]:
        chain = self.directory.scope_chain(c.id)
        self._open_for(c, chain)
        res = self._assess(c, chain, [pupil_id], now)[pupil_id]
        stream = self.current_stream(c.organisation_id, pupil_id)
        cat = catalogue().view(audience=audience,
                               show_bars=self._setting("readiness.show_entry_bars", chain)
                               is True)
        chosen = [i.pathway_id for i in self._interests(c.organisation_id, pupil_id)]
        by_id = {p["id"]: p for p in cat["pathways"]}
        mine = {r.subject: r for r in res}
        interests = []
        for pid in chosen:
            p = by_id[pid]
            interests.append({
                "pathway": p,
                "subjects": [self._subject_view(mine[s], False) for s in p["subjects"]
                             if s in mine],
                "bridges": [b for b in cat["bridges"] if pid in b["opens"]],
            })
        return {
            "pupil_id": str(pupil_id), "audience": audience, "grade": c.grade,
            "track": TRACK_OF_STREAM.get(stream) if stream else None,
            "subjects": [self._subject_view(r, True) for r in res],
            "interests": interests, "catalogue": cat,
            "note_en": NOTE_EN, "note_ar": NOTE_AR,
            "no_track_note": None if stream else NO_STREAM_NOTE,
            "placeholder_note": self._placeholder(chain, self._profile(chain)),
            "evidence": "supervised_checks_only", "method_version": method.METHOD_VERSION,
        }

    def class_view(self, actor_id: UUID, class_id: UUID, now: datetime) -> dict[str, Any]:
        """The teacher's view: each pupil's guidance per subject (by pupil id, never ranked) and
        the standards most of the class is still working towards, to plan teaching."""
        c = self._require_staff(actor_id, class_id)
        chain = self.directory.scope_chain(c.id)
        self._open_for(c, chain)
        pupils = sorted(self.directory.pupils_in(class_id), key=str)
        res = self._assess(c, chain, pupils, now)
        reteach: dict[tuple[str, str], int] = {}
        ids: dict[str, str] = {}
        for rows in res.values():
            for r in rows:
                for s in r.standards:
                    if s.status is method.Status.WORKING_TOWARDS:
                        ids[s.code] = str(s.standard_id)
                        reteach[(r.subject, s.code)] = reteach.get((r.subject, s.code), 0) + 1
        top = sorted(reteach.items(), key=lambda kv: (-kv[1], kv[0]))[:10]
        return {
            "class_id": str(class_id), "grade": c.grade,
            "pupils": [{"pupil_id": str(p),
                        "track": TRACK_OF_STREAM.get(st) if (st := self.current_stream(
                            c.organisation_id, p)) else None,
                        "subjects": [self._subject_view(r, False) for r in res[p]]}
                       for p in pupils],
            "no_track_recorded": [str(p) for p in pupils
                                  if self.current_stream(c.organisation_id, p) is None],
            "class_focus": [{"subject": s, "standard_id": ids[code], "code": code,
                             "pupils_working_towards": n}
                            for (s, code), n in top],
            "catalogue": catalogue().view(audience="staff"),
            "placeholder_note": self._placeholder(chain, self._profile(chain)),
            "evidence": "supervised_checks_only", "method_version": method.METHOD_VERSION,
        }

    def stem_view(self, pupil_id: UUID, class_id: UUID, now: datetime) -> dict[str, Any]:
        """STEM track awareness (from `readiness.stem_awareness_from_grade`): which pathways each
        track usually opens, bridge routes, and the maths, science and computing standards of
        the pupil's current grade that their supervised checks show as secure. The pathway list
        is the same for every pupil; nothing is recommended or ruled out."""
        c = self._require_pupil(pupil_id, class_id)
        chain = self.directory.scope_chain(c.id)
        if self._setting("readiness.enabled", chain) is not True:
            raise Refused("readiness guidance is switched off for this school")
        start = self._int("readiness.stem_awareness_from_grade", chain)
        if c.grade < start:
            raise Refused(f"the STEM pathways page starts in grade {start}")
        stream = self.current_stream(c.organisation_id, pupil_id)
        secured = []
        for subject in STEM_SUBJECTS:
            fw = self._framework(subject, chain)
            scope = self.standards.in_scope(fw, c.grade, stream)
            if not scope:
                continue
            ids = {s.id: s for s in scope}
            latest: dict[UUID, Any] = {}
            for r in self.loop.check_results_for(c.organisation_id, [pupil_id], subject):
                if r.standard_id in ids:
                    latest[r.standard_id] = r
            profile = self._profile(chain)
            n = sum(1 for r in latest.values() if not r.low_n and r.band is not None
                    and not r.below_minimum and r.band < profile.focus_from_band)
            secured.append({"subject": subject, "name_en": subjects.get(subject).name_en,
                            "name_ar": subjects.get(subject).name_ar, "grade": c.grade,
                            "secured": n, "standards_in_grade": len(scope)})
        cat = catalogue().view(audience="pupil", show_bars=False)
        return {
            "pupil_id": str(pupil_id), "grade": c.grade,
            "pathways": [p for p in cat["pathways"] if p["stem"]],
            "tracks": cat["certificate"]["tracks"], "bridges": cat["bridges"],
            "secured_so_far": secured,
            "track_choice_note_en": cat["track_choice_note_en"],
            "track_choice_note_ar": cat["track_choice_note_ar"],
            "evidence": "supervised_checks_only",
        }
