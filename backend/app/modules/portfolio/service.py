"""Portfolio service (B5): the KG-6 learning portfolio.

Rules kept by code, each with a test:
- Only for classes up to `portfolio.max_grade` (KG-6 by default) and while `portfolio.enabled`.
- Photos, audio and video of a child need a linked parent's recorded consent; withdrawing it
  hides those items and deletes their files at once.
- Teachers add items to pupils in their own classes; pupils add their own only where
  `portfolio.pupils_can_add`, and the teacher reviews each before the family sees it.
- Families see published items shared with them, for their own child only. Pupils see their
  own. Nobody sees another child's portfolio, and there is no class wall of children's photos.
- No marks: items are tagged to standards and may carry a teacher's next-step comment.
- Family notes that may disclose harm go to the welfare queue by reference.

Authorised by memberships, rosters and parent links (invariant 7); creating calls take client
keys (invariant 6); `now` is server time (invariant 5).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.comms import screen
from app.modules.comms.notifier import Recipient, SqlNotifier
from app.modules.comms.ports import Directory
from app.modules.contracts import files
from app.modules.contracts import safeguarding as sg
from app.modules.contracts.notify import Urgency
from app.modules.contracts.privacy import log_access
from app.modules.policy import loader
from app.modules.policy.registry import REGISTRY, Value
from app.modules.policy.resolve import resolve
from app.modules.policy.store import ScopeChain, SettingStore
from app.modules.portfolio.models import (
    AREAS,
    CAPTION_MAX,
    COMMENT_MAX,
    FAMILY_NOTE_MAX,
    KINDS,
    MEDIA,
    FamilyNote,
    Item,
    MediaConsent,
)
from app.modules.schools.service import SchoolClass
from app.modules.tenancy.memberships import Role
from app.modules.tenancy.query import scoped
from app.modules.tenancy.scopes import Level

STAFF = (Role.TEACHER, Role.SCHOOL_LEADER, Role.SCHOOL_ADMIN)
PURPOSE = "b5.portfolio"
MAX_STANDARDS = 5
CONTENT_TYPES = {
    "photo": ("image/jpeg", "image/png", "image/webp", "image/heic"),
    "audio": ("audio/mpeg", "audio/mp4", "audio/webm", "audio/ogg", "audio/wav"),
    "video": ("video/mp4", "video/webm", "video/quicktime"),
    "document": ("application/pdf", "image/jpeg", "image/png"),
}


class Forbidden(PermissionError):
    pass


class NotFound(LookupError):
    pass


class Refused(ValueError):
    pass


def _text(value: str | None, name: str, max_len: int) -> str | None:
    v = (value or "").strip()
    if not v:
        return None
    if len(v) > max_len:
        raise Refused(f"{name} is longer than {max_len} characters")
    return v


@dataclass
class PortfolioService:
    db: Session
    directory: Directory
    settings_store: SettingStore

    def setting(self, key: str, chain: ScopeChain) -> Value:
        loader.load()
        REGISTRY.get(key)
        return resolve(key, self.settings_store.records(key, chain)).value

    @property
    def store(self) -> files.FileStore:
        return files.file_store(self.db)

    # ---- access ----------------------------------------------------------------------------

    def _class(self, class_id: UUID) -> SchoolClass:
        c = self.directory.school_class(class_id)
        if c is None:
            raise NotFound("class")
        return c

    def _is_staff(self, actor_id: UUID, c: SchoolClass) -> bool:
        for m in self.directory.memberships_for(actor_id):
            if m.organisation_id != c.organisation_id or m.role not in STAFF:
                continue
            if m.role is Role.TEACHER:
                if m.scope_level is Level.CLASS and m.scope_id == c.id:
                    return True
            elif m.scope_level is Level.SCHOOL:
                return True
        return False

    def _open_class(self, class_id: UUID, pupil_id: UUID) -> tuple[SchoolClass, ScopeChain]:
        """The class, if the portfolio is on for it and the pupil is on its roster."""
        c = self._class(class_id)
        if pupil_id not in set(self.directory.pupils_in(class_id)):
            raise NotFound("pupil")
        chain = self.directory.scope_chain(class_id)
        if self.setting("portfolio.enabled", chain) is not True:
            raise Refused("the portfolio is switched off for this class")
        top = self.setting("portfolio.max_grade", chain)
        if not isinstance(top, int) or c.grade > top:
            raise Refused("the portfolio is for younger grades in this school")
        return c, chain

    def _staff_pupil(self, actor_id: UUID, class_id: UUID,
                     pupil_id: UUID) -> tuple[SchoolClass, ScopeChain]:
        c = self._class(class_id)
        if not self._is_staff(actor_id, c):
            raise Forbidden("not staff for this class")
        return self._open_class(class_id, pupil_id)

    def _item(self, item_id: UUID) -> Item:
        it = self.db.get(Item, item_id)
        if it is None:
            raise NotFound("item")
        return it

    def _staff_item(self, actor_id: UUID, item_id: UUID) -> Item:
        it = self._item(item_id)
        if not self._is_staff(actor_id, self._class(it.class_id)):
            raise NotFound("item")
        return it

    def _family_item(self, parent_id: UUID, item_id: UUID) -> Item:
        it = self._item(item_id)
        if not (self.directory.is_parent_of(parent_id, it.pupil_id) and it.status == "published"
                and it.share_with_family):
            raise NotFound("item")
        return it

    # ---- consent ---------------------------------------------------------------------------

    def media_consent(self, pupil_id: UUID) -> str:
        """'given', 'withdrawn' or 'none' (never asked)."""
        last = self.db.scalar(select(MediaConsent.action).where(MediaConsent.pupil_id == pupil_id)
                              .order_by(MediaConsent.at.desc(), MediaConsent.id.desc()).limit(1))
        return {"give": "given", "withdraw": "withdrawn"}.get(last or "", "none")

    def set_media_consent(self, parent_id: UUID, pupil_id: UUID, give: bool,
                          now: datetime) -> str:
        if not self.directory.is_parent_of(parent_id, pupil_id):
            raise NotFound("pupil")
        cs = self.directory.classes_of_pupil(pupil_id)
        if not cs:
            raise NotFound("pupil")
        want = "give" if give else "withdraw"
        if self.media_consent(pupil_id) != ("given" if give else "withdrawn"):
            self.db.add(MediaConsent(organisation_id=cs[0].organisation_id, pupil_id=pupil_id,
                                     parent_id=parent_id, action=want, at=now))
            self.db.flush()
        if not give:
            self._remove_media(pupil_id, now)
        return self.media_consent(pupil_id)

    def _remove_media(self, pupil_id: UUID, now: datetime) -> None:
        rows = list(self.db.scalars(select(Item).where(Item.pupil_id == pupil_id,
                                                       Item.kind.in_(MEDIA),
                                                       Item.file_id.is_not(None))))
        for it in rows:
            if it.file_id is not None:
                self.store.delete(it.file_id, organisation_id=it.organisation_id, actor_id=None)
            it.file_id, it.status, it.hidden_at = None, "hidden", now
        self.db.flush()

    # ---- adding ----------------------------------------------------------------------------

    def upload(self, actor_id: UUID, class_id: UUID, pupil_id: UUID, *, kind: str,
               filename: str, content_type: str, data: bytes,
               as_pupil: bool = False) -> files.StoredFile:
        """Store a file for a coming item. Media need consent before a byte is kept."""
        c, chain = self._adder(actor_id, class_id, pupil_id, as_pupil)
        if kind not in CONTENT_TYPES:
            raise Refused("notes have no file")
        if content_type not in CONTENT_TYPES[kind]:
            raise Refused(f"a {kind} must be one of {CONTENT_TYPES[kind]}")
        if kind in MEDIA and self.media_consent(pupil_id) != "given":
            raise Refused("a parent has not agreed to photos, audio or video of this child")
        try:
            return self.store.put(organisation_id=c.organisation_id, owner_id=actor_id,
                                  filename=filename[:120] or kind, content_type=content_type,
                                  data=data, scope=files.FileScope.PRIVATE, purpose=PURPOSE,
                                  pupil_id=pupil_id)
        except files.FileError as e:
            raise Refused(str(e)) from e

    def _adder(self, actor_id: UUID, class_id: UUID, pupil_id: UUID,
               as_pupil: bool) -> tuple[SchoolClass, ScopeChain]:
        if not as_pupil:
            return self._staff_pupil(actor_id, class_id, pupil_id)
        c, chain = self._open_class(class_id, pupil_id)
        if self.setting("portfolio.pupils_can_add", chain) is not True:
            raise Refused("pupils cannot add to their portfolio in this class")
        return c, chain

    def add_item(self, actor_id: UUID, class_id: UUID, pupil_id: UUID, *, kind: str,
                 file_id: UUID | None, caption: str | None, caption_language: str | None,
                 standard_ids: Sequence[UUID], share_with_family: bool, client_key: str,
                 now: datetime, as_pupil: bool = False, area: str = "learning") -> Item:
        """`as_pupil`: the pupil `pupil_id` (signed in as `actor_id`) adds their own work; it
        waits for the teacher. Otherwise a teacher adds it and the family sees it at once."""
        c, _ = self._adder(actor_id, class_id, pupil_id, as_pupil)
        existing = self.db.scalar(select(Item).where(Item.pupil_id == pupil_id,
                                                     Item.client_key == client_key))
        if existing is not None:
            return existing
        if kind not in KINDS:
            raise Refused(f"kind must be one of {KINDS}")
        if area not in AREAS:
            raise Refused(f"area must be one of {AREAS}")
        text = _text(caption, "caption", CAPTION_MAX)
        if text is not None and caption_language not in ("ar", "en"):
            raise Refused("say which language the caption is in")
        if kind == "note":
            if file_id is not None or text is None:
                raise Refused("a note is a caption without a file")
        else:
            if file_id is None:
                raise Refused("attach the file")
            try:
                f = self.store.get(file_id, organisation_id=c.organisation_id)
            except files.FileNotFound as e:
                raise NotFound("file") from e
            if f.pupil_id != pupil_id or f.purpose != PURPOSE:
                raise NotFound("file")
            if kind in MEDIA and self.media_consent(pupil_id) != "given":
                raise Refused("a parent has not agreed to photos, audio or video of this child")
        if len(standard_ids) > MAX_STANDARDS:
            raise Refused(f"tag at most {MAX_STANDARDS} standards")
        it = Item(organisation_id=c.organisation_id, class_id=class_id, pupil_id=pupil_id,
                  kind=kind, area=area, file_id=file_id, caption=text,
                  caption_language=caption_language if text else None,
                  standard_ids=[str(s) for s in dict.fromkeys(standard_ids)], added_by=actor_id,
                  added_by_role="pupil" if as_pupil else "teacher",
                  status="pending" if as_pupil else "published",
                  share_with_family=share_with_family, client_key=client_key, created_at=now,
                  published_at=None if as_pupil else now)
        self.db.add(it)
        self.db.flush()
        reason = screen.concern(text or "")
        if reason is not None:
            sg.raise_flag(self.db, sg.FlagSource.PUPIL if as_pupil else sg.FlagSource.TEACHER,
                          [pupil_id], sg.FlagReason(reason),
                          sg.ExcerptRef("b5.portfolio_item", it.id),
                          organisation_id=c.organisation_id,
                          raised_by=None if as_pupil else actor_id)
        if it.status == "published":
            self._tell_family(it, now)
        return it

    def _tell_family(self, it: Item, now: datetime) -> None:
        if not it.share_with_family:
            return
        notifier = SqlNotifier(self.db, settings_store=self.settings_store, clock=lambda: now)
        for p in self.directory.parents_of([it.pupil_id]).get(it.pupil_id, ()):
            notifier.queue(Recipient(p, it.organisation_id, "parent"), "b5.portfolio_item",
                           {"item_id": str(it.id), "pupil_id": str(it.pupil_id)},
                           Urgency.ROUTINE, dedupe_key=f"b5.portfolio:{it.id}")

    # ---- the teacher's review --------------------------------------------------------------

    def review(self, actor_id: UUID, item_id: UUID, *, publish: bool,
               teacher_comment: str | None, now: datetime) -> Item:
        it = self._staff_item(actor_id, item_id)
        comment = _text(teacher_comment, "comment", COMMENT_MAX)
        if comment is not None:
            it.teacher_comment = comment
        if publish:
            if it.status == "hidden" and it.kind != "note" and it.file_id is None:
                raise Refused("the file was removed")
            if it.status != "published":
                it.status, it.published_at, it.hidden_at = "published", now, None
                self.db.flush()
                self._tell_family(it, now)
        elif it.status != "hidden":
            it.status, it.hidden_at = "hidden", now
        self.db.flush()
        return it

    # ---- views -----------------------------------------------------------------------------

    def _json(self, it: Item, *, staff: bool) -> dict[str, Any]:
        url = (self.store.get_signed_url(it.file_id, organisation_id=it.organisation_id)
               if it.file_id is not None else None)
        out: dict[str, Any] = {
            "id": str(it.id), "kind": it.kind, "area": it.area, "caption": it.caption,
            "caption_language": it.caption_language, "standard_ids": it.standard_ids,
            "teacher_comment": it.teacher_comment, "file_url": url,
            "added_by": it.added_by_role, "created_at": it.created_at.isoformat()}
        if staff:
            out.update({"status": it.status, "share_with_family": it.share_with_family})
        notes = list(self.db.scalars(select(FamilyNote).where(FamilyNote.item_id == it.id)
                                     .order_by(FamilyNote.created_at)))
        out["family_notes"] = [{"body": n.body, "at": n.created_at.isoformat()} for n in notes]
        return out

    def for_staff(self, actor_id: UUID, class_id: UUID, pupil_id: UUID) -> dict[str, Any]:
        c, _ = self._staff_pupil(actor_id, class_id, pupil_id)
        log_access(self.db, viewer_id=actor_id, pupil_ids=[pupil_id], what="b5.portfolio",
                   organisation_id=c.organisation_id)
        rows = self.db.scalars(scoped(select(Item).where(Item.pupil_id == pupil_id),
                                      Item.organisation_id, {c.organisation_id})
                               .order_by(Item.created_at.desc(), Item.id))
        return {"pupil_id": str(pupil_id), "media_consent": self.media_consent(pupil_id),
                "items": [self._json(i, staff=True) for i in rows]}

    def pending(self, actor_id: UUID, class_id: UUID) -> list[dict[str, Any]]:
        c = self._class(class_id)
        if not self._is_staff(actor_id, c):
            raise Forbidden("not staff for this class")
        rows = list(self.db.scalars(scoped(select(Item).where(Item.class_id == class_id,
                                                              Item.status == "pending"),
                                           Item.organisation_id, {c.organisation_id})
                                    .order_by(Item.created_at, Item.id)))
        log_access(self.db, viewer_id=actor_id, pupil_ids=[i.pupil_id for i in rows],
                   what="b5.portfolio_pending", organisation_id=c.organisation_id)
        return [{**self._json(i, staff=True), "pupil_id": str(i.pupil_id)} for i in rows]

    def for_family(self, parent_id: UUID, pupil_id: UUID) -> dict[str, Any]:
        if not self.directory.is_parent_of(parent_id, pupil_id):
            raise NotFound("pupil")
        rows = self.db.scalars(select(Item).where(
            Item.pupil_id == pupil_id, Item.status == "published",
            Item.share_with_family.is_(True)).order_by(Item.created_at.desc(), Item.id))
        return {"pupil_id": str(pupil_id), "media_consent": self.media_consent(pupil_id),
                "items": [self._json(i, staff=False) for i in rows]}

    def for_pupil(self, pupil_id: UUID, class_id: UUID) -> dict[str, Any]:
        _, chain = self._open_class(class_id, pupil_id)
        rows = self.db.scalars(select(Item).where(
            Item.pupil_id == pupil_id, Item.status.in_(("published", "pending")))
            .order_by(Item.created_at.desc(), Item.id))
        return {"can_add": self.setting("portfolio.pupils_can_add", chain) is True,
                "media_consent": self.media_consent(pupil_id),
                "items": [{**self._json(i, staff=False), "waiting": i.status == "pending"}
                          for i in rows]}

    # ---- family notes ----------------------------------------------------------------------

    def add_family_note(self, parent_id: UUID, item_id: UUID, body: str, client_key: str,
                        now: datetime) -> FamilyNote:
        it = self._family_item(parent_id, item_id)
        if self.setting("portfolio.family_notes",
                        self.directory.school_chain(it.organisation_id)) is not True:
            raise Refused("family notes are switched off by the school")
        existing = self.db.scalar(select(FamilyNote).where(FamilyNote.parent_id == parent_id,
                                                           FamilyNote.client_key == client_key))
        if existing is not None:
            return existing
        text = _text(body, "note", FAMILY_NOTE_MAX)
        if text is None:
            raise Refused("the note is empty")
        n = FamilyNote(organisation_id=it.organisation_id, item_id=it.id, parent_id=parent_id,
                       body=text, client_key=client_key, created_at=now)
        self.db.add(n)
        self.db.flush()
        reason = screen.concern(text)
        if reason is not None:
            sg.raise_flag(self.db, sg.FlagSource.MESSAGE, [it.pupil_id], sg.FlagReason(reason),
                          sg.ExcerptRef("b5.portfolio_note", n.id),
                          organisation_id=it.organisation_id)
        return n
