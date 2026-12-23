"""Open Badges 3.0 credentials for the learner passport (method `ob3-v1`).

A badge records one thing: the pupil secured one Qatar standard, in work a teacher checked
(supervised, oral, project or teacher-marked). It is signed by the school's issuer profile with
Rasikh's Ed25519 key as a VC-JWT, so anyone can verify it without asking Rasikh, and Rasikh can
still answer "valid" or "revoked".

Rules (each has a test):
- Practice never earns a badge (ADR 0003): the evidence source must be a reported source.
- A badge is never called a qualification, certificate, diploma or NQF level (LIC-10). Its
  achievement type is "Competency".
- No pupil name or school id in the credential: the subject is a salted hash of the pupil id.
- The setting `interop.badges_enabled` must be on; only staff of the pupil's school award, a
  teacher only for pupils in their classes; only a school leader or admin defines achievements.
- Awards are idempotent per (achievement, pupil); a revoked award stays, with who and why.
- No rankings, counts against classmates, streaks or points.
"""

import hashlib
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import jwt
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.contracts.evidence import EvidenceSource, is_reported_evidence
from app.modules.contracts.privacy import log_access
from app.modules.identity.models import User
from app.modules.interop import case
from app.modules.interop.access import Access, NotFound, Refused
from app.modules.interop.keys import Keys
from app.modules.interop.models import BadgeAchievement, BadgeAward
from app.modules.schools.access import Actor
from app.modules.standards.service import SqlStandardsService

METHOD_VERSION = "ob3-v1"
SETTING = "interop.badges_enabled"
OFF = "Badges are switched off for this school."
CONTEXT = ["https://www.w3.org/ns/credentials/v2",
           "https://purl.imsglobal.org/spec/ob/v3p0/context-3.0.3.json"]
# Words a badge must never use about itself (LIC-10); checked on every text a school writes.
FORBIDDEN_WORDS = ("qualification", "certificate", "certification", "diploma", "degree",
                   "nqf", "شهادة", "مؤهل", "دبلوم")
DESCRIPTION_EN = ("Records that the pupil secured this Qatar curriculum standard in school "
                  "work a teacher checked. It is not a qualification.")
DESCRIPTION_AR = ("يسجّل أن الطالب أتقن هذا المعيار من معايير المنهج القطري في عمل مدرسي "
                  "تحقق منه المعلم. وليس مؤهلًا دراسيًا.")


def _now() -> datetime:
    return datetime.now(UTC)


def _clean(text: str | None, field: str, max_len: int) -> str | None:
    if text is None or not text.strip():
        return None
    t = " ".join(text.split())[:max_len]
    low = t.lower()
    if any(w in low for w in FORBIDDEN_WORDS):
        raise Refused(f"The {field} must not describe a badge as a qualification or "
                      "certificate: a badge records a standard the pupil secured.")
    return t


@dataclass
class BadgeService:
    db: Session
    access: Access
    keys: Keys
    api_base: str
    now: Callable[[], datetime] = _now

    # ---- achievements --------------------------------------------------------------------

    def define(self, actor: Actor, org_id: UUID, *, framework_code: str, standard_code: str,
               name_ar: str | None, name_en: str | None, criteria_ar: str | None = None,
               criteria_en: str | None = None) -> BadgeAchievement:
        if not actor.leads_school(org_id):
            raise NotFound
        self.access.require_on(org_id, SETTING, OFF)
        std = SqlStandardsService(self.db)
        fw = std.framework(framework_code)
        if fw is None or std.standard(fw.id, standard_code) is None:
            raise Refused("Choose a standard from a loaded framework")
        names = (_clean(name_ar, "Arabic name", 200), _clean(name_en, "English name", 200))
        if not any(names):
            raise Refused("Give the badge a name in Arabic or English")
        existing = self.db.scalar(select(BadgeAchievement).where(
            BadgeAchievement.organisation_id == org_id,
            BadgeAchievement.standard_code == standard_code))
        if existing is not None:
            return existing  # idempotent: one achievement per standard per school
        row = BadgeAchievement(
            organisation_id=org_id, framework_code=framework_code, standard_code=standard_code,
            name_ar=names[0], name_en=names[1],
            criteria_ar=_clean(criteria_ar, "Arabic criteria", 1000),
            criteria_en=_clean(criteria_en, "English criteria", 1000), created_by=actor.person_id)
        self.db.add(row)
        self.db.flush()
        return row

    def achievements(self, actor: Actor, org_id: UUID) -> list[BadgeAchievement]:
        self.access.require_staff(actor, org_id)
        return list(self.db.scalars(select(BadgeAchievement).where(
            BadgeAchievement.organisation_id == org_id, BadgeAchievement.retired_at.is_(None))
            .order_by(BadgeAchievement.standard_code)))

    # ---- awards --------------------------------------------------------------------------

    def _may_award(self, actor: Actor, org_id: UUID, pupil_id: UUID) -> None:
        if actor.leads_school(org_id):
            return
        if any(actor.teaches(c.id) for c in self.access.schools.classes_of_pupil(pupil_id)):
            return
        raise NotFound

    def award(self, actor: Actor, achievement_id: UUID, pupil_id: UUID, *,
              evidence_source: str, evidence_ref: str | None = None) -> BadgeAward:
        ach = self.db.get(BadgeAchievement, achievement_id)
        if ach is None or ach.retired_at is not None:
            raise NotFound
        self.access.require_staff(actor, ach.organisation_id)
        pupil = self.access.schools.live_pupil(pupil_id)
        if pupil is None or pupil.organisation_id != ach.organisation_id:
            raise NotFound
        self._may_award(actor, ach.organisation_id, pupil_id)
        self.access.require_on(ach.organisation_id, SETTING, OFF)
        try:
            source = EvidenceSource(evidence_source)
        except ValueError:
            raise Refused("Unknown evidence source") from None
        if not is_reported_evidence(source):
            raise Refused("Practice does not earn a badge: award it for supervised, oral, "
                          "project or teacher-checked work.")
        live = self.db.scalar(select(BadgeAward).where(
            BadgeAward.achievement_id == ach.id, BadgeAward.pupil_id == pupil_id,
            BadgeAward.revoked_at.is_(None)))
        if live is not None:
            return live  # idempotent (invariant 6)
        row = BadgeAward(organisation_id=ach.organisation_id, achievement_id=ach.id,
                         pupil_id=pupil_id, evidence_source=source.value,
                         evidence_ref=(evidence_ref or None) and evidence_ref[:100],
                         awarded_by=actor.person_id, awarded_at=self.now(),
                         method_version=METHOD_VERSION)
        self.db.add(row)
        self.db.flush()
        return row

    def class_awards(self, actor: Actor, class_id: UUID) -> dict[str, Any]:
        """The class's roster with each pupil's live badges, for its teachers and leaders. Class
        list order, no totals: badges are never compared."""
        c = self.access.schools.class_for(actor, class_id)
        pupils = list(self.access.schools.pupils_in(class_id))
        names = self.access.schools.pupil_names(c.organisation_id, pupils)
        rows = self.db.execute(
            select(BadgeAward, BadgeAchievement)
            .join(BadgeAchievement, BadgeAchievement.id == BadgeAward.achievement_id)
            .where(BadgeAward.pupil_id.in_(pupils), BadgeAward.revoked_at.is_(None))
            .order_by(BadgeAward.awarded_at)).all()
        log_access(self.db, viewer_id=actor.person_id, pupil_ids=pupils, what="b10.badges_class",
                   organisation_id=c.organisation_id, object_id=class_id)
        return {
            "organisation_id": str(c.organisation_id), "name": c.name,
            "enabled": self.access.setting(c.organisation_id, SETTING) is True,
            "can_withdraw": actor.leads_school(c.organisation_id),
            "pupils": [{"pupil_id": str(p), "name": names.get(p, ""), "badges": [
                {"id": str(r.id), "achievement_id": str(a.id), "standard_code": a.standard_code,
                 "name_ar": a.name_ar, "name_en": a.name_en,
                 "evidence_source": r.evidence_source,
                 "awarded_at": r.awarded_at.isoformat()}
                for r, a in rows if r.pupil_id == p]} for p in pupils]}

    def revoke(self, actor: Actor, award_id: uuid.UUID, reason: str) -> BadgeAward:
        row = self.db.get(BadgeAward, award_id)
        if row is None or not actor.leads_school(row.organisation_id):
            raise NotFound
        if row.revoked_at is None:
            if not reason.strip():
                raise Refused("Say why the badge is revoked")
            row.revoked_at, row.revoked_by = self.now(), actor.person_id
            row.revoke_reason = reason.strip()[:200]
            self.db.flush()
        return row

    # ---- the learner passport ------------------------------------------------------------

    def _may_read(self, user: User, pupil_id: UUID, what: str) -> UUID:
        """The pupil's school, if `user` is the pupil, their linked parent, or staff of their
        school (staff views are logged for the privacy view); NotFound otherwise."""
        pupil = self.access.schools.live_pupil(pupil_id)
        if pupil is None:
            raise NotFound
        own = self.access.schools.pupil_of(user.id)
        if own is not None and own.id == pupil_id:
            return pupil.organisation_id
        if any(c.id == pupil_id for c in self.access.schools.children_of(user.id)):
            return pupil.organisation_id
        if self.access.actor(user).is_staff_of(pupil.organisation_id):
            log_access(self.db, viewer_id=user.id, pupil_ids=[pupil_id], what=what,
                       organisation_id=pupil.organisation_id)
            return pupil.organisation_id
        raise NotFound

    def passport(self, user: User, pupil_id: UUID) -> list[dict[str, Any]]:
        """The learner passport: the pupil's live badges, for the pupil, their linked parent or
        their school's staff. Ordered by date; never compared with anyone else's."""
        self._may_read(user, pupil_id, "b10.learner_passport")
        rows = self.db.execute(
            select(BadgeAward, BadgeAchievement)
            .join(BadgeAchievement, BadgeAchievement.id == BadgeAward.achievement_id)
            .where(BadgeAward.pupil_id == pupil_id, BadgeAward.revoked_at.is_(None))
            .order_by(BadgeAward.awarded_at)).all()
        return [{"id": str(r.id), "standard_code": a.standard_code, "name_ar": a.name_ar,
                 "name_en": a.name_en, "evidence_source": r.evidence_source,
                 "awarded_at": r.awarded_at.isoformat()} for r, a in rows]

    def credential(self, user: User, award_id: UUID) -> str:
        """The signed OpenBadgeCredential (VC-JWT) the pupil or parent can keep or share."""
        row = self.db.get(BadgeAward, award_id)
        if row is None or row.revoked_at is not None:
            raise NotFound
        self._may_read(user, row.pupil_id, "b10.badge_credential")
        payload = self.credential_json(row)
        return jwt.encode({**payload, "iss": payload["issuer"]["id"], "jti": payload["id"],
                           "nbf": int(row.awarded_at.timestamp()),
                           "sub": payload["credentialSubject"]["id"]},
                          self.keys.badge, algorithm="EdDSA",
                          headers={"kid": self.keys.badge_public_jwk["kid"], "typ": "JWT"})

    # ---- public documents ----------------------------------------------------------------

    def issuer_url(self, org_id: UUID) -> str:
        return f"{self.api_base}/api/v1/interop/badges/issuers/{org_id}"

    def achievement_json(self, ach: BadgeAchievement) -> dict[str, Any]:
        name = ach.name_ar or ach.name_en or ach.standard_code
        criteria = ach.criteria_ar or ach.criteria_en or DESCRIPTION_AR
        return {
            "id": f"{self.api_base}/api/v1/interop/badges/achievements/{ach.id}",
            "type": ["Achievement"], "achievementType": "Competency", "name": name,
            "description": f"{DESCRIPTION_AR} {DESCRIPTION_EN}",
            "criteria": {"narrative": criteria},
            "alignment": [{
                "type": ["Alignment"], "targetName": ach.standard_code,
                "targetCode": ach.standard_code, "targetFramework": ach.framework_code,
                "targetType": "CFItem",
                "targetUrl": (f"{self.api_base}{case.PATH}/CFItems/"
                              f"{case.ident(ach.framework_code, 'std:' + ach.standard_code)}"),
            }],
            "inLanguage": "ar" if ach.name_ar else "en",
        }

    def issuer_json(self, org_id: UUID) -> dict[str, Any]:
        org = self.access.schools.organisation(org_id)
        if org is None:
            raise NotFound
        jwk = self.keys.badge_public_jwk
        return {"@context": CONTEXT, "id": self.issuer_url(org_id), "type": ["Profile"],
                "name": org.name_ar or org.name,
                "verificationMethod": [{"id": f"{self.issuer_url(org_id)}#{jwk['kid']}",
                                        "type": "JsonWebKey", "controller":
                                            self.issuer_url(org_id), "publicKeyJwk": jwk}]}

    def credential_json(self, row: BadgeAward) -> dict[str, Any]:
        ach = self.db.get(BadgeAchievement, row.achievement_id)
        if ach is None:  # pragma: no cover - foreign key
            raise NotFound
        org = self.access.schools.organisation(row.organisation_id)
        salt = hashlib.sha256(f"{row.id}:salt".encode()).hexdigest()[:16]
        identity = hashlib.sha256(f"{row.pupil_id}{salt}".encode()).hexdigest()
        return {
            "@context": CONTEXT, "id": f"urn:uuid:{row.id}",
            "type": ["VerifiableCredential", "OpenBadgeCredential"],
            "issuer": {"id": self.issuer_url(row.organisation_id), "type": ["Profile"],
                       "name": (org.name_ar or org.name) if org else ""},
            "validFrom": row.awarded_at.isoformat(),
            "name": ach.name_ar or ach.name_en or ach.standard_code,
            "credentialSubject": {
                "id": f"urn:uuid:{uuid.uuid5(uuid.NAMESPACE_URL, identity)}",
                "type": ["AchievementSubject"],
                "identifier": [{"type": "IdentityObject", "identityHash": f"sha256${identity}",
                                "identityType": "identifier", "hashed": True, "salt": salt}],
                "achievement": self.achievement_json(ach),
            },
            "evidence": [{"type": ["Evidence"],
                          "narrative": f"Teacher-checked evidence: {row.evidence_source}."}],
        }

    def public_achievement(self, achievement_id: UUID) -> dict[str, Any]:
        ach = self.db.get(BadgeAchievement, achievement_id)
        if ach is None:
            raise NotFound
        return {"@context": CONTEXT, **self.achievement_json(ach)}

    def status(self, award_id: UUID) -> dict[str, Any]:
        """What a verifier may learn: valid or revoked, and when. Nothing about the pupil."""
        row = self.db.get(BadgeAward, award_id)
        if row is None:
            raise NotFound
        return {"id": f"urn:uuid:{row.id}",
                "status": "revoked" if row.revoked_at else "valid",
                "revoked_at": row.revoked_at.isoformat() if row.revoked_at else None}
