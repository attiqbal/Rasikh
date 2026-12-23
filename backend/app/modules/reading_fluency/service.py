"""Reading fluency service: the only way other modules (and the API) use fluency checks.

Every call names the acting person and is authorised by memberships, rosters and parent links
(invariant 7). State changes are idempotent (invariant 6): a reading carries a client key, and
submitting the same marking twice returns the same result. The minute is timed by the server
(invariant 5) and scored by deterministic code (invariant 1).

Teacher-administered: the pupil reads from a card or screen, the teacher taps errors on their
own screen. Pupils never see a timer, a number or a comparison with anyone else.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.modules.learning_loop import evidence
from app.modules.policy import loader
from app.modules.policy.registry import REGISTRY, Value
from app.modules.policy.resolve import resolve
from app.modules.policy.store import ScopeChain, SettingStore
from app.modules.reading_fluency import benchmarks, probes, scoring
from app.modules.reading_fluency.benchmarks import Band, Kind
from app.modules.reading_fluency.models import AudioConsent, Reading, Recording, Window
from app.modules.reading_fluency.ports import AudioStore, Directory, Guardians, PupilConsent
from app.modules.schools.service import SchoolClass
from app.modules.standards.provenance import Provenance
from app.modules.tenancy.memberships import Membership, Role
from app.modules.tenancy.query import scoped
from app.modules.tenancy.scopes import Level

STAFF = (Role.TEACHER, Role.SCHOOL_LEADER, Role.SCHOOL_ADMIN)
WINDOW_ROLES = {Level.NATION: (Role.AUTHORITY_ADMIN,), Level.REGION: (Role.AUTHORITY_ADMIN,),
                Level.SCHOOL: (Role.SCHOOL_ADMIN, Role.SCHOOL_LEADER)}
MAX_WINDOW = timedelta(days=42)
MIN_WINDOW = timedelta(minutes=30)
SUBMIT_GRACE = timedelta(minutes=15)  # marking must be saved soon after the minute ends


class Forbidden(PermissionError):
    pass


class NotFound(LookupError):
    pass


class Refused(ValueError):
    """A request the rules do not allow, with a reason a person can read."""


@dataclass
class ReadingFluencyService:
    db: Session
    directory: Directory
    settings_store: SettingStore
    guardians: Guardians
    consent: PupilConsent
    audio: AudioStore

    # ---- authorisation ---------------------------------------------------------------------

    def _class(self, class_id: UUID) -> SchoolClass:
        c = self.directory.school_class(class_id)
        if c is None:
            raise NotFound("class")
        return c

    def _require_staff(self, actor_id: UUID, class_id: UUID) -> SchoolClass:
        """A teacher of this class, or staff with a school-wide membership in its school."""
        c = self._class(class_id)
        for m in self.directory.memberships_for(actor_id):
            if m.organisation_id != c.organisation_id or m.role not in STAFF:
                continue
            if m.scope_level is Level.SCHOOL or (m.scope_level is Level.CLASS
                                                 and m.scope_id == class_id):
                return c
        raise Forbidden("not staff for this class")

    def _require_scope_role(self, actor_id: UUID, level: Level, scope_id: UUID,
                            roles: Sequence[Role]) -> Membership:
        for m in self.directory.memberships_for(actor_id):
            if m.scope_level is level and m.scope_id == scope_id and m.role in roles:
                return m
        raise Forbidden(f"needs {', '.join(roles)} at this {level.name.lower()}")

    def _reading(self, actor_id: UUID, reading_id: UUID) -> tuple[Reading, SchoolClass]:
        r = self.db.get(Reading, reading_id)
        if r is None:
            raise NotFound("reading")
        try:
            c = self._require_staff(actor_id, r.class_id)
        except Forbidden:
            raise NotFound("reading") from None  # not found = not visible
        return r, c

    # ---- settings --------------------------------------------------------------------------

    def setting(self, key: str, chain: ScopeChain) -> Value:
        loader.load()
        d = REGISTRY.get(key)
        others = ({d.requires: self.settings_store.records(d.requires, chain)}
                  if d.requires else None)
        return resolve(key, self.settings_store.records(key, chain), others=others).value

    def _int(self, key: str, chain: ScopeChain) -> int:
        v = self.setting(key, chain)
        if not isinstance(v, int) or isinstance(v, bool):
            raise TypeError(f"{key} is not a whole number")
        return v

    # ---- reading weeks (windows) -----------------------------------------------------------

    def create_window(self, actor_id: UUID, *, level: Level, scope_id: UUID, grade: int,
                      opens_at: datetime, closes_at: datetime, supervised: bool, locked: bool,
                      client_key: str) -> Window:
        """An authority pushes a reading week to the schools below it, or a school sets its own.
        Only supervised readings in a window are check evidence; only locked authority windows
        are national evidence (learning_loop.evidence)."""
        roles = WINDOW_ROLES.get(level)
        if roles is None:
            raise Refused("reading weeks are set at nation, region or school level")
        self._require_scope_role(actor_id, level, scope_id, roles)
        found = self.db.scalar(select(Window).where(Window.scope_id == scope_id,
                                                    Window.client_key == client_key))
        if found:
            return found
        if grade not in probes.GRADES:
            raise Refused("fluency checks are for KG to grade 3")
        if opens_at.tzinfo is None or closes_at.tzinfo is None:
            raise Refused("window times must carry a time zone")
        if not MIN_WINDOW <= closes_at - opens_at <= MAX_WINDOW:
            raise Refused("a reading week is open for between 30 minutes and 6 weeks")
        if locked and not level.is_authority:
            raise Refused("only an authority can lock a reading week")
        chain = ScopeChain(**{_chain_field(level): scope_id})
        w = Window(client_key=client_key, grade=grade, scope_level=int(level), scope_id=scope_id,
                   organisation_id=scope_id if level is Level.SCHOOL else None,
                   opens_at=opens_at, closes_at=closes_at, supervised=supervised, locked=locked,
                   benchmark_profile=str(self.setting("fluency.benchmark_profile", chain)),
                   created_by=actor_id)
        self.db.add(w)
        self.db.flush()
        return w

    def weeks_at(self, actor_id: UUID, level: Level, scope_id: UUID, now: datetime
                 ) -> list[Window]:
        """The reading weeks this authority or school set that have not ended."""
        self._require_scope_role(actor_id, level, scope_id, WINDOW_ROLES.get(level, ()))
        return list(self.db.scalars(select(Window).where(
            Window.scope_level == int(level), Window.scope_id == scope_id,
            Window.deleted_at.is_(None), Window.closes_at > now).order_by(Window.opens_at)))

    def remove_week(self, actor_id: UUID, window_id: UUID, now: datetime) -> None:
        """Only before it opens: readings taken in a week keep the week they counted for."""
        w = self.db.get(Window, window_id)
        if w is None or w.deleted_at is not None:
            raise NotFound("reading week")
        level = Level(w.scope_level)
        try:
            self._require_scope_role(actor_id, level, w.scope_id, WINDOW_ROLES.get(level, ()))
        except Forbidden:
            raise NotFound("reading week") from None
        if w.opens_at <= now:
            raise Refused("this reading week has already opened")
        w.deleted_at = now
        self.db.flush()

    def open_weeks(self, actor_id: UUID, class_id: UUID, now: datetime) -> list[Window]:
        """The reading weeks open now for this class, the authority's first."""
        c = self._require_staff(actor_id, class_id)
        ids = {int(k): v for k, v in self.directory.scope_chain(class_id).ids().items()}
        rows = self.db.scalars(select(Window).where(
            Window.scope_id.in_(list(ids.values())), Window.grade == c.grade,
            Window.deleted_at.is_(None), Window.opens_at <= now, Window.closes_at > now)
            .order_by(Window.scope_level, Window.opens_at))
        return [w for w in rows if ids.get(w.scope_level) == w.scope_id]

    def kinds_for(self, grade: int) -> list[Kind]:
        """What a pupil in this grade can be asked to read."""
        return [k for k in Kind if any(p.kind is k and grade in p.grades
                                       for p in probes.bank().values())]

    def _window_for(self, window_id: UUID, class_id: UUID, c: SchoolClass,
                    now: datetime) -> Window:
        w = self.db.get(Window, window_id)
        if w is None or w.deleted_at is not None:
            raise NotFound("reading week")
        chain = self.directory.scope_chain(class_id)
        if chain.ids().get(Level(w.scope_level)) != w.scope_id or w.grade != c.grade:
            raise NotFound("reading week")
        if not w.opens_at <= now < w.closes_at:
            raise Refused("this reading week is not open")
        return w

    # ---- readings --------------------------------------------------------------------------

    def start(self, actor_id: UUID, class_id: UUID, pupil_id: UUID, kind: Kind, now: datetime,
              *, client_key: str, window_id: UUID | None = None) -> dict[str, Any]:
        """The teacher starts a one-minute reading. The server clock starts now."""
        c = self._require_staff(actor_id, class_id)
        found = self.db.scalar(select(Reading).where(
            Reading.organisation_id == c.organisation_id, Reading.client_key == client_key))
        if found:
            if found.pupil_id != pupil_id or found.kind != kind.value:
                raise Refused("this client key was used for another reading")
            return self._started(found)
        if pupil_id not in set(self.directory.pupils_in(class_id)):
            raise NotFound("pupil")
        if not self.consent.data_allowed(pupil_id):
            raise Refused("this pupil's parent has not consented yet, or consent was withdrawn")
        if c.grade not in probes.GRADES:
            raise Refused("fluency checks are for KG to grade 3")
        chain = self.directory.scope_chain(class_id)
        cap = self._int("fluency.max_readings_per_pupil_per_week", chain)
        recent = self.db.scalar(select(func.count()).select_from(Reading).where(
            Reading.pupil_id == pupil_id, Reading.started_at > now - timedelta(days=7)))
        if (recent or 0) >= cap:
            raise Refused(f"this pupil has read {cap} times in the last 7 days; let them rest")
        window = self._window_for(window_id, class_id, c, now) if window_id else None
        last_form = self.db.scalar(select(Reading.form).where(
            Reading.pupil_id == pupil_id, Reading.kind == kind.value)
            .order_by(Reading.started_at.desc()).limit(1))
        try:
            probe = probes.choose(kind, c.grade, last_form)
        except probes.ProbeError as e:
            raise Refused(str(e)) from e
        tier = evidence.tier_for(
            in_window=window is not None, supervised=bool(window and window.supervised),
            scope_level=Level(window.scope_level) if window else None,
            locked=bool(window and window.locked))
        r = Reading(client_key=client_key, organisation_id=c.organisation_id, class_id=class_id,
                    pupil_id=pupil_id, teacher_id=actor_id,
                    window_id=window.id if window else None, grade=c.grade, kind=kind.value,
                    probe_key=probe.key, probe_set=probe.set_key, form=probe.form,
                    probe_provenance=probe.provenance.value, tier=tier.value, status="started",
                    started_at=now)
        self.db.add(r)
        self.db.flush()
        return self._started(r)

    def _started(self, r: Reading) -> dict[str, Any]:
        probe = probes.bank()[r.probe_key]
        return {"reading_id": r.id, "status": r.status, "started_at": r.started_at,
                "tier": r.tier, "probe": probe.public(),
                "placeholder": probe.provenance is not Provenance.OFFICIAL}

    def finish(self, actor_id: UUID, reading_id: UUID, now: datetime) -> Reading:
        """The pupil read the last item before the minute ended: stop the clock now."""
        r, _ = self._reading(actor_id, reading_id)
        if r.finished_at is not None or r.status != "started":
            return r
        limit = probes.bank()[r.probe_key].time_limit_s
        if now - r.started_at < timedelta(seconds=limit):
            r.finished_at = now
            self.db.flush()
        return r

    def submit(self, actor_id: UUID, reading_id: UUID, now: datetime, *, attempted: int,
               errors: Sequence[int], questions_right: Sequence[int] = (),
               stopped: bool = False) -> dict[str, Any]:
        """Save the teacher's marking and score it. `stopped` means the teacher ended the
        reading early (the pupil was upset or unwell): it is kept but not scored."""
        r, c = self._reading(actor_id, reading_id)
        marking = (attempted, sorted(set(errors)), sorted(set(questions_right)))
        if r.status != "started":
            same = (r.status == "stopped" and stopped) or (
                r.status == "scored" and not stopped
                and (r.attempted, r.error_positions or [], r.right_positions or []) == marking)
            if same:
                return self._result(r)
            raise Refused("this reading was already saved with different marking")
        probe = probes.bank()[r.probe_key]
        limit = timedelta(seconds=probe.time_limit_s)
        if now - r.started_at > limit + SUBMIT_GRACE:
            raise Refused("marking must be saved within 15 minutes of the reading; start again")
        r.submitted_at = now
        if stopped:
            r.status = "stopped"
            self.db.flush()
            return self._result(r)
        if r.finished_at is not None:
            seconds = (r.finished_at - r.started_at).total_seconds()
        elif now - r.started_at >= limit:
            seconds = float(probe.time_limit_s)
        else:
            raise Refused("the minute is not over: press finished if the pupil read every item, "
                          "or stop the reading")
        try:
            s = scoring.score(scoring.Marking(len(probe.items), attempted, frozenset(errors),
                                              seconds, probe.time_limit_s))
            asked: list[int] = []
            if probe.kind is Kind.PASSAGE and not s.discontinued:
                asked = scoring.questions_to_ask([q.after_item for q in probe.questions],
                                                 attempted)
                scoring.comprehension(asked, frozenset(questions_right))
            elif questions_right:
                raise scoring.ScoringRefused("no comprehension questions for this reading")
        except scoring.ScoringRefused as e:
            raise Refused(str(e)) from e
        profile = self._profile(r, c)
        band = profile.band(Kind(r.kind), r.grade, s.per_minute, s.accuracy)
        r.status = "scored"
        r.attempted, r.error_positions = attempted, marking[1]
        r.questions_asked, r.right_positions = len(asked), marking[2]
        r.correct, r.seconds, r.per_minute = s.correct, s.seconds, s.per_minute
        r.accuracy, r.discontinued = s.accuracy, s.discontinued
        r.band = band.value if band else None
        r.method_version, r.profile_key = s.method, profile.key
        r.reportable = evidence.reportable(evidence.Tier(r.tier), probe.provenance,
                                           profile.provenance)
        self.db.flush()
        return self._result(r)

    def _profile(self, r: Reading, c: SchoolClass) -> benchmarks.Profile:
        key = None
        if r.window_id is not None:
            w = self.db.get(Window, r.window_id)
            key = w.benchmark_profile if w else None
        key = key or str(self.setting("fluency.benchmark_profile",
                                      self.directory.scope_chain(r.class_id)))
        return benchmarks.PROFILES[key]

    def _result(self, r: Reading) -> dict[str, Any]:
        """The teacher's view of one reading: the score, the band in words, what was missed
        and the next step. Never a rank or a comparison with other pupils."""
        probe = probes.bank()[r.probe_key]
        out: dict[str, Any] = {"reading_id": r.id, "pupil_id": r.pupil_id, "kind": r.kind,
                               "status": r.status, "tier": r.tier, "at": r.started_at,
                               "placeholder": probe.provenance is not Provenance.OFFICIAL}
        if r.status != "scored":
            return out
        profile = benchmarks.PROFILES[str(r.profile_key)]
        band = Band(r.band) if r.band else None
        out.update({
            "per_minute": r.per_minute, "accuracy": r.accuracy, "correct": r.correct,
            "attempted": r.attempted, "seconds": r.seconds, "discontinued": r.discontinued,
            "band": r.band, "profile_key": r.profile_key, "method_version": r.method_version,
            "reportable": r.reportable,
            "missed": [probe.items[i] for i in (r.error_positions or [])],
            "comprehension": ({"asked": r.questions_asked, "right": len(r.right_positions or [])}
                              if r.questions_asked else None),
            "next_step": benchmarks.next_step(Kind(r.kind), band, r.accuracy, profile),
        })
        return out

    # ---- teacher views ---------------------------------------------------------------------

    def class_overview(self, actor_id: UUID, class_id: UUID, now: datetime
                       ) -> list[dict[str, Any]]:
        """Each pupil's latest scored reading per kind and whether a listen is due, in roster
        order (never sorted by score)."""
        c = self._require_staff(actor_id, class_id)
        chain = self.directory.scope_chain(class_id)
        weeks = self._int("fluency.relisten_after_weeks", chain)
        roster = list(self.directory.pupils_in(class_id))
        rows = self.db.scalars(scoped(select(Reading), Reading.organisation_id,
                                      {c.organisation_id})
                               .where(Reading.pupil_id.in_(roster), Reading.status == "scored")
                               .order_by(Reading.started_at))
        latest: dict[UUID, dict[str, Reading]] = {}
        for r in rows:
            latest.setdefault(r.pupil_id, {})[r.kind] = r
        out = []
        for p in roster:
            by_kind = latest.get(p, {})
            last = max((r.started_at for r in by_kind.values()), default=None)
            support = any(r.band == Band.NEEDS_SUPPORT for r in by_kind.values())
            interval = timedelta(weeks=weeks) / (2 if support else 1)
            out.append({"pupil_id": p,
                        "latest": {k: self._result(r) for k, r in sorted(by_kind.items())},
                        "listen_due": last is None or now - last >= interval})
        return out

    def pupil_history(self, actor_id: UUID, class_id: UUID, pupil_id: UUID
                      ) -> list[dict[str, Any]]:
        """One pupil's readings, oldest first: growth against their own earlier readings."""
        c = self._require_staff(actor_id, class_id)
        if pupil_id not in set(self.directory.pupils_in(class_id)):
            raise NotFound("pupil")
        rows = self.db.scalars(scoped(select(Reading), Reading.organisation_id,
                                      {c.organisation_id})
                               .where(Reading.pupil_id == pupil_id)
                               .order_by(Reading.started_at))
        return [self._result(r) for r in rows]

    def evidence_for(self, organisation_id: UUID, pupil_ids: Sequence[UUID]
                     ) -> list[dict[str, Any]]:
        """Reported evidence for school reports (WS5): supervised, official readings only.
        Practice and placeholder readings never leave this module as evidence."""
        rows = self.db.scalars(scoped(select(Reading), Reading.organisation_id,
                                      {organisation_id})
                               .where(Reading.pupil_id.in_(list(pupil_ids)),
                                      Reading.reportable.is_(True)))
        out = []
        for r in rows:
            evidence.require_reported(evidence.Tier(r.tier), "a fluency reading")
            out.append({"pupil_id": r.pupil_id, "kind": r.kind, "grade": r.grade,
                        "tier": r.tier, "per_minute": r.per_minute, "accuracy": r.accuracy,
                        "band": r.band, "profile_key": r.profile_key,
                        "method_version": r.method_version, "at": r.started_at})
        return out

    # ---- audio (off unless permitted, enabled and consented) -------------------------------

    def set_audio_consent(self, parent_id: UUID, pupil_id: UUID, organisation_id: UUID,
                          grant: bool, now: datetime) -> bool:
        """A linked parent grants or withdraws consent for their own child. Withdrawing
        deletes the child's recordings at once."""
        if not self.guardians.is_parent_of(parent_id, pupil_id):
            raise NotFound("pupil")
        if self.audio_consented(pupil_id) == grant:
            return grant
        self.db.add(AudioConsent(organisation_id=organisation_id, pupil_id=pupil_id,
                                 parent_id=parent_id, action="grant" if grant else "withdraw",
                                 at=now))
        self.db.flush()
        if not grant:
            self._delete_recordings(select(Recording).where(Recording.pupil_id == pupil_id),
                                    now)
        return grant

    def audio_consented(self, pupil_id: UUID) -> bool:
        last = self.db.scalar(select(AudioConsent.action).where(AudioConsent.pupil_id == pupil_id)
                              .order_by(AudioConsent.at.desc(), AudioConsent.id.desc()).limit(1))
        return last == "grant"

    def audio_allowed(self, class_id: UUID, pupil_id: UUID) -> bool:
        chain = self.directory.scope_chain(class_id)
        return (self.setting("fluency.audio_recording_enabled", chain) is True
                and self.audio_consented(pupil_id))

    def attach_recording(self, actor_id: UUID, reading_id: UUID, storage_ref: str,
                         now: datetime) -> Recording:
        """Record where the teacher's device stored the audio. Refused unless the authority
        permits, the school enabled and the parent consented; deleted after the retention
        period. The caller must delete the upload if this is refused."""
        r, _ = self._reading(actor_id, reading_id)
        if not self.audio_allowed(r.class_id, r.pupil_id):
            raise Refused("recording is not allowed for this pupil")
        if now - r.started_at > timedelta(hours=1):
            raise Refused("a recording is attached during the reading, not later")
        found = self.db.scalar(select(Recording).where(Recording.reading_id == r.id))
        if found:
            if found.storage_ref != storage_ref:
                raise Refused("this reading already has a recording")
            return found
        days = self._int("fluency.audio_retention_days", self.directory.scope_chain(r.class_id))
        rec = Recording(reading_id=r.id, organisation_id=r.organisation_id, pupil_id=r.pupil_id,
                        storage_ref=storage_ref, delete_after=now + timedelta(days=days))
        self.db.add(rec)
        self.db.flush()
        return rec

    def record(self, actor_id: UUID, reading_id: UUID, now: datetime, *, content_type: str,
               data: bytes) -> Recording:
        """Store and attach a recording. Every yes is checked before a byte is stored."""
        r, _ = self._reading(actor_id, reading_id)
        if not self.audio_allowed(r.class_id, r.pupil_id):
            raise Refused("recording is not allowed for this pupil")
        found = self.db.scalar(select(Recording).where(Recording.reading_id == r.id))
        if found:
            return found
        if now - r.started_at > timedelta(hours=1):
            raise Refused("a recording is attached during the reading, not later")
        days = self._int("fluency.audio_retention_days", self.directory.scope_chain(r.class_id))
        ref = self.audio.save(organisation_id=r.organisation_id, teacher_id=actor_id,
                              pupil_id=r.pupil_id, content_type=content_type, data=data,
                              days=days)
        return self.attach_recording(actor_id, reading_id, ref, now)

    def audio_choice(self, parent_id: UUID, pupil_id: UUID) -> dict[str, Any]:
        """A parent's own choice, and whether any of the child's classes records at all."""
        if not self.guardians.is_parent_of(parent_id, pupil_id):
            raise NotFound("pupil")
        asked = any(self.setting("fluency.audio_recording_enabled",
                                 self.directory.scope_chain(c)) is True
                    for c in self.guardians.classes_of(pupil_id))
        return {"asked": asked, "granted": self.audio_consented(pupil_id)}

    def recording_ref(self, actor_id: UUID, reading_id: UUID) -> str | None:
        """For the class's teachers only, to listen back. Parents and pupils never get it."""
        r, _ = self._reading(actor_id, reading_id)
        rec = self.db.scalar(select(Recording).where(Recording.reading_id == r.id,
                                                     Recording.deleted_at.is_(None)))
        return rec.storage_ref if rec else None

    def purge_recordings(self, now: datetime) -> int:
        """Nightly: delete recordings past their time or whose consent was withdrawn."""
        expired = self._delete_recordings(
            select(Recording).where(Recording.delete_after <= now), now)
        withdrawn = 0
        for pupil in set(self.db.scalars(select(Recording.pupil_id)
                                         .where(Recording.deleted_at.is_(None)))):
            if not self.audio_consented(pupil):
                withdrawn += self._delete_recordings(
                    select(Recording).where(Recording.pupil_id == pupil), now)
        return expired + withdrawn

    def _delete_recordings(self, stmt: Any, now: datetime) -> int:
        n = 0
        for rec in self.db.scalars(stmt.where(Recording.deleted_at.is_(None))):
            if rec.storage_ref:
                self.audio.delete(rec.storage_ref)
            rec.storage_ref, rec.deleted_at = None, now
            n += 1
        self.db.flush()
        return n

    # ---- erasure ---------------------------------------------------------------------------

    def erase_pupil(self, pupil_id: UUID, now: datetime) -> None:
        """WS3's withdrawal and leaving runs call this: audio first, then every row."""
        self._delete_recordings(select(Recording).where(Recording.pupil_id == pupil_id), now)
        self.db.execute(delete(Recording).where(Recording.pupil_id == pupil_id))
        self.db.execute(delete(Reading).where(Reading.pupil_id == pupil_id))
        self.db.execute(delete(AudioConsent).where(AudioConsent.pupil_id == pupil_id))
        self.db.flush()


def _chain_field(level: Level) -> str:
    return {Level.NATION: "nation", Level.REGION: "region", Level.SCHOOL: "school",
            Level.CLASS: "klass"}[level]
