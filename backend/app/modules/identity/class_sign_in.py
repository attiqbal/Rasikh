"""Picture and QR sign-in for the youngest pupils, on a classroom device. Rasikh 2031, stream B4
part 2. Tables and the reasoning: class_sign_in_models.

Who learns better: a KG to Grade 2 class starts its digital work in seconds instead of a teacher
typing twenty usernames, so lesson time goes to learning.

Rules (each has a test in tests/test_b4_class_sign_in.py):
- Only a teacher of the class (or a school leader) sets up a device or issues pictures, and only
  for a class at or below `identity.picture_sign_in_max_grade` when
  `identity.young_pupil_sign_in` is not "off".
- Pictures and QR cards work only on a device set up for that pupil's class: from anywhere else
  there is nothing to try them against.
- The three pictures are drawn at random by Rasikh (children do not pick "1, 2, 3"), stored as a
  password hash, and locked after five wrong tries until the teacher issues new ones.
- A pupil who has left, or whose parent's consent is not in place, cannot sign in this way
  either (schools.service.pupils_for_device).
- QR cards only when the school chose "pictures_and_qr"; a new card replaces the old one.
"""

import secrets
from dataclasses import dataclass
from datetime import timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.admin_audit import service as audit
from app.modules.contracts.privacy import log_access
from app.modules.identity import security
from app.modules.identity.class_sign_in_models import ClassDevice, PictureSecret
from app.modules.identity.models import User
from app.modules.identity.sso_service import now
from app.modules.policy.catalogue_b4 import PICTURE_SIGN_IN_MAX_GRADE, YOUNG_PUPIL_SIGN_IN
from app.modules.schools import models as school_models
from app.modules.schools.access import Actor
from app.modules.schools.service import Invalid, NotFound, Schools
from app.modules.schools.store import DbSettingStore, chain_for
from app.modules.tenancy.scopes import Level

# Picture ids 0-11. The web app draws each one and names it in Arabic and English (b4.pic.*).
PICTURES = ("cat", "fish", "moon", "sun", "tree", "flower", "car", "ball", "apple", "star",
            "camel", "house")
SECRET_LENGTH = 3
MAX_TRIES = 5
DEVICE_TTL = timedelta(days=180)
DEVICE_COOKIE = "rasikh_class_device"


class DeviceUnknown(Exception):
    """No set-up classroom device (missing, expired or removed)."""


class PicturesLocked(Exception):
    """Five wrong tries: the teacher issues new pictures."""


class WrongPictures(Exception):
    pass


@dataclass
class Card:
    pupil_id: UUID
    name: str
    pictures: list[int]
    qr: str | None  # shown once, for printing


def _joined(pictures: list[int]) -> str:
    return "-".join(str(p) for p in pictures)


class ClassSignIn:
    def __init__(self, db: Session, schools: Schools) -> None:
        self.db, self.schools = db, schools
        self.store = DbSettingStore(db)

    # ---- settings -----------------------------------------------------------------------
    def _value(self, key: str, org_id: UUID) -> Any:
        return self.store.resolve(key, chain_for(self.db, Level.SCHOOL, org_id)).value

    def mode(self, org_id: UUID) -> str:
        return str(self._value(YOUNG_PUPIL_SIGN_IN.key, org_id))

    def _max_grade(self, org_id: UUID) -> int:
        return int(self._value(PICTURE_SIGN_IN_MAX_GRADE.key, org_id))

    def _young_class(self, klass: school_models.SchoolClass) -> None:
        if self.mode(klass.organisation_id) == "off":
            raise Invalid("Picture sign-in is switched off for this school.")
        if klass.grade > self._max_grade(klass.organisation_id):
            raise Invalid("Picture sign-in is for the youngest classes only. Older pupils use "
                          "their username and secret.")

    # ---- teacher: devices ---------------------------------------------------------------
    def set_up_device(self, actor: Actor, class_id: UUID, label: str) -> tuple[str, ClassDevice]:
        klass = self.schools.class_for(actor, class_id)
        self._young_class(klass)
        token = security.new_token()
        dev = ClassDevice(organisation_id=klass.organisation_id, class_id=klass.id,
                          token_hash=security.token_hash(token),
                          label=" ".join(label.split())[:60] or klass.name[:60],
                          created_by=actor.person_id, expires_at=now() + DEVICE_TTL)
        self.db.add(dev)
        self.db.flush()
        audit.record(self.db, actor.person_id, "class_device_set_up", "identity_class_device",
                     str(dev.id), {"class_id": str(klass.id)})
        return token, dev

    def devices(self, actor: Actor, class_id: UUID) -> list[ClassDevice]:
        klass = self.schools.class_for(actor, class_id)
        return list(self.db.scalars(select(ClassDevice).where(
            ClassDevice.class_id == klass.id, ClassDevice.revoked_at.is_(None),
            ClassDevice.expires_at > now()).order_by(ClassDevice.created_at)))

    def remove_device(self, actor: Actor, class_id: UUID, device_id: UUID) -> None:
        klass = self.schools.class_for(actor, class_id)
        dev = self.db.scalar(select(ClassDevice).where(ClassDevice.id == device_id,
                                                       ClassDevice.class_id == klass.id))
        if dev is None:
            raise NotFound
        if dev.revoked_at is None:
            dev.revoked_at = now()
            audit.record(self.db, actor.person_id, "class_device_removed",
                         "identity_class_device", str(dev.id), None)
            self.db.flush()

    # ---- teacher: pictures and cards ----------------------------------------------------
    def overview(self, actor: Actor, class_id: UUID) -> list[dict[str, Any]]:
        klass = self.schools.class_for(actor, class_id)
        pupils = self.schools.roster(actor, class_id)
        rows = {r.pupil_id: r for r in self.db.scalars(select(PictureSecret).where(
            PictureSecret.pupil_id.in_([p.id for p in pupils])))}
        log_access(self.db, viewer_id=actor.person_id, organisation_id=klass.organisation_id,
                   object_id=klass.id, what="b4.picture_sign_in_overview",
                   pupil_ids=[p.id for p in pupils])
        return [{"pupil_id": str(p.id), "name": p.display_name,
                 "pictures": p.id in rows, "locked": bool(rows.get(p.id)
                                                          and rows[p.id].locked_at),
                 "qr_card": bool(rows.get(p.id) and rows[p.id].qr_hash)} for p in pupils]

    def issue(self, actor: Actor, class_id: UUID, pupil_ids: list[UUID] | None) -> list[Card]:
        """New pictures (and a QR card when allowed) for these pupils of the class, or for every
        pupil who has none yet. Replaces old ones and clears a lock. Idempotent per call only in
        effect (old secrets stop working), so the web asks before reissuing."""
        klass = self.schools.class_for(actor, class_id)
        self._young_class(klass)
        qr = self.mode(klass.organisation_id) == "pictures_and_qr"
        max_grade = self._max_grade(klass.organisation_id)
        pupils = [p for p in self.schools.roster(actor, class_id) if p.grade <= max_grade]
        existing = {r.pupil_id: r for r in self.db.scalars(select(PictureSecret).where(
            PictureSecret.pupil_id.in_([p.id for p in pupils])).with_for_update())}
        if pupil_ids is None:
            pupils = [p for p in pupils if p.id not in existing]
        else:
            wanted = set(pupil_ids)
            pupils = [p for p in pupils if p.id in wanted]
            if len(pupils) != len(wanted):
                raise NotFound
        rng = secrets.SystemRandom()
        cards: list[Card] = []
        for p in pupils:
            pictures = rng.sample(range(len(PICTURES)), SECRET_LENGTH)
            token = security.new_token() if qr else None
            row = existing.get(p.id) or PictureSecret(pupil_id=p.id,
                                                      organisation_id=p.organisation_id)
            row.secret_hash = security.hash_password(_joined(pictures))
            row.qr_hash = security.token_hash(token) if token else None
            row.failed_attempts, row.locked_at = 0, None
            row.issued_by, row.issued_at = actor.person_id, now()
            self.db.add(row)
            cards.append(Card(p.id, p.display_name, pictures, token))
        self.db.flush()
        if cards:
            audit.record(self.db, actor.person_id, "picture_sign_in_issued", "schools_class",
                         str(klass.id), {"pupils": len(cards), "qr": qr})
            log_access(self.db, viewer_id=actor.person_id, organisation_id=klass.organisation_id,
                       object_id=klass.id, what="b4.picture_sign_in_cards",
                       pupil_ids=[c.pupil_id for c in cards])
        return cards

    # ---- the classroom device ------------------------------------------------------------
    def device(self, token: str | None) -> ClassDevice:
        if not token:
            raise DeviceUnknown
        dev = self.db.scalar(select(ClassDevice).where(
            ClassDevice.token_hash == security.token_hash(token)))
        if dev is None or dev.revoked_at is not None or dev.expires_at <= now():
            raise DeviceUnknown
        klass = self.schools.class_on_device(dev.class_id)
        try:
            self._young_class(klass)
        except Invalid as exc:  # the school switched it off, or the class moved up a grade
            raise DeviceUnknown from exc
        dev.last_used_at = now()
        return dev

    def device_view(self, token: str | None) -> dict[str, Any]:
        """What the sign-in screen shows: the class and its pupils' names (first name and
        initial). Only on a device a teacher set up for this class."""
        dev = self.device(token)
        klass = self.schools.class_on_device(dev.class_id)
        pupils = self.schools.pupils_for_device(dev.class_id)
        ready = {r.pupil_id: r for r in self.db.scalars(select(PictureSecret).where(
            PictureSecret.pupil_id.in_([p.id for p in pupils])))}
        return {"class_name": klass.name, "grade": klass.grade,
                "qr": self.mode(klass.organisation_id) == "pictures_and_qr",
                "pupils": [{"id": str(p.id), "name": p.display_name,
                            "locked": ready[p.id].locked_at is not None}
                           for p in pupils if p.id in ready]}

    def sign_in_pictures(self, token: str | None, pupil_id: UUID, pictures: list[int]) -> User:
        dev = self.device(token)
        try:
            pupil, user = self.schools.pupil_user_for_device(dev.class_id, pupil_id)
        except NotFound as exc:
            raise WrongPictures from exc
        row = self.db.scalar(select(PictureSecret).where(
            PictureSecret.pupil_id == pupil.id).with_for_update())
        if row is None:
            raise WrongPictures
        if row.locked_at is not None:
            raise PicturesLocked
        if not security.verify_password(row.secret_hash, _joined(pictures)):
            row.failed_attempts += 1
            if row.failed_attempts >= MAX_TRIES:
                row.locked_at = now()
                audit.record(self.db, None, "picture_sign_in_locked", "schools_pupil",
                             str(pupil.id), None)
            self.db.flush()
            raise PicturesLocked if row.locked_at else WrongPictures
        row.failed_attempts = 0
        self.db.flush()
        return user

    def sign_in_qr(self, token: str | None, card: str) -> User:
        dev = self.device(token)
        klass = self.schools.class_on_device(dev.class_id)
        if self.mode(klass.organisation_id) != "pictures_and_qr":
            raise WrongPictures
        row = self.db.scalar(select(PictureSecret).where(
            PictureSecret.qr_hash == security.token_hash(card)))
        if row is None or row.locked_at is not None:
            raise WrongPictures
        try:
            _, user = self.schools.pupil_user_for_device(dev.class_id, row.pupil_id)
        except NotFound as exc:
            raise WrongPictures from exc
        return user
