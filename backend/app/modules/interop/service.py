"""Interop service for QTI and CASE: the only way the API and other modules use them.

- QTI import puts items in the school's staging area (`interop_qti_items`, status `staged`);
  a teacher of the school accepts or rejects each one. Accepting tags the item to its standards
  through the B0 tag contract (kind `b10.qti_item`); nothing is published to the exam engine's
  bank (invariant 4: published engine items change only by a new version, with review).
- QTI export of engine items (Examutor content, with answer keys) is for Rasikh staff only;
  staff of a school may export their school's accepted items.
- CASE packages are public (the standards are published documents); a signed-in download is
  logged in `interop_case_exports`.
"""

import hashlib
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.contracts.standards_tags import StandardTag, UnknownStandard, tag_object
from app.modules.interop import case, qti
from app.modules.interop.access import Access, NotFound, Refused
from app.modules.interop.models import CaseExport, QtiImportRun, QtiItem
from app.modules.question_bank import service as qb
from app.modules.schools.access import Actor
from app.modules.standards.service import (
    FrameworkExport,
    SqlStandardsService,
    framework_export,
)

TAG_KIND = "b10.qti_item"
MAX_UPLOAD = 25_000_000
QTI_OFF = "Importing items is switched off for this school."


@dataclass
class InteropService:
    db: Session
    access: Access

    # ---- CASE ----------------------------------------------------------------------------

    def case_frameworks(self) -> list[FrameworkExport]:
        out = []
        for fw in SqlStandardsService(self.db).frameworks():
            ex = framework_export(self.db, fw.code)
            if ex is not None and ex.standards:  # placeholders hold no standards
                out.append(ex)
        return out

    def case_export(self, doc_id: str) -> FrameworkExport:
        for fw in SqlStandardsService(self.db).frameworks():
            if case.ident(fw.code) == doc_id:
                ex = framework_export(self.db, fw.code)
                if ex is not None and ex.standards:
                    return ex
        raise NotFound

    def log_case_download(self, ex: FrameworkExport, user_id: UUID | None) -> None:
        self.db.add(CaseExport(framework_code=ex.framework.code, framework_hash=ex.content_hash,
                               method_version=case.METHOD_VERSION, requested_by=user_id))
        self.db.flush()

    # ---- QTI import ----------------------------------------------------------------------

    def _known_standards(self, item: qti.QtiItemData) -> tuple[list[str], list[str]]:
        """(known codes, unknown codes) of an item, checked against loaded frameworks."""
        if not item.standard_codes:
            return [], []
        std = SqlStandardsService(self.db)
        fw = std.framework(item.framework_code) if item.framework_code else None
        if fw is None:
            return [], list(item.standard_codes)
        known = [c for c in item.standard_codes if std.standard(fw.id, c) is not None]
        return known, [c for c in item.standard_codes if c not in known]

    def import_qti(self, actor: Actor, org_id: UUID, filename: str, data: bytes
                   ) -> QtiImportRun:
        self.access.require_staff(actor, org_id)
        self.access.require_on(org_id, "interop.qti_import_enabled", QTI_OFF)
        if len(data) > MAX_UPLOAD:
            raise Refused("The file is too large")
        try:
            result = qti.read(filename, data)
        except qti.QtiError as exc:
            raise Refused(str(exc)) from exc
        run = QtiImportRun(organisation_id=org_id, started_by=actor.person_id,
                           filename=filename[:200],
                           content_hash=hashlib.sha256(data).hexdigest(),
                           items_found=len(result.items) + len(result.errors), items_staged=0,
                           errors=list(result.errors))
        self.db.add(run)
        self.db.flush()
        for item in result.items:
            known, unknown = self._known_standards(item)
            if unknown:
                run.errors = [*run.errors, {"file": item.identifier,
                                            "error": f"unknown standards dropped: {unknown}"}]
            digest = item.content_hash()
            exists = self.db.scalar(select(QtiItem.id).where(
                QtiItem.organisation_id == org_id, QtiItem.identifier == item.identifier,
                QtiItem.content_hash == digest))
            if exists is not None:
                continue  # the same item imported again: idempotent
            self.db.add(QtiItem(organisation_id=org_id, run_id=run.id,
                                identifier=item.identifier, title=item.title,
                                language=item.language, interaction=item.interaction,
                                content={**item.content(), "framework": item.framework_code},
                                standard_codes=known, content_hash=digest))
            run.items_staged += 1
        self.db.flush()
        return run

    def staged(self, actor: Actor, org_id: UUID, status: str = "staged") -> list[QtiItem]:
        self.access.require_staff(actor, org_id)
        return list(self.db.scalars(select(QtiItem).where(
            QtiItem.organisation_id == org_id, QtiItem.status == status)
            .order_by(QtiItem.created_at, QtiItem.identifier)))

    def review(self, actor: Actor, item_id: UUID, accept: bool) -> QtiItem:
        item = self.db.get(QtiItem, item_id)
        if item is None:
            raise NotFound
        self.access.require_staff(actor, item.organisation_id)
        if item.status != "staged":
            if (item.status == "accepted") == accept:
                return item  # idempotent
            raise Refused("This item was already reviewed")
        if accept:
            if not item.standard_codes:
                raise Refused("Tag the item to at least one Qatar standard before accepting it")
            fw = SqlStandardsService(self.db).framework(str(item.content.get("framework")))
            if fw is None:
                raise Refused("The item's framework is not loaded")
            try:
                tag_object(self.db, TAG_KIND, item.id,
                           [StandardTag(fw.id, c) for c in item.standard_codes],
                           organisation_id=item.organisation_id)
            except UnknownStandard as exc:
                raise Refused(str(exc)) from exc
        item.status = "accepted" if accept else "rejected"
        item.reviewed_by, item.reviewed_at = actor.person_id, datetime.now(UTC)
        self.db.flush()
        return item

    def set_standards(self, actor: Actor, item_id: UUID, framework_code: str,
                      codes: Sequence[str]) -> QtiItem:
        item = self.db.get(QtiItem, item_id)
        if item is None:
            raise NotFound
        self.access.require_staff(actor, item.organisation_id)
        if item.status != "staged":
            raise Refused("Only staged items can be re-tagged")
        std = SqlStandardsService(self.db)
        fw = std.framework(framework_code)
        if fw is None or not codes or any(std.standard(fw.id, c) is None for c in codes):
            raise Refused("Choose standards from a loaded framework")
        item.content = {**item.content, "framework": framework_code}
        item.standard_codes = list(dict.fromkeys(codes))
        self.db.flush()
        return item

    # ---- QTI export ----------------------------------------------------------------------

    def export_school_items(self, actor: Actor, org_id: UUID) -> bytes:
        self.access.require_staff(actor, org_id)
        rows = self.staged(actor, org_id, status="accepted")
        return qti.package([qti.QtiItemData(
            r.identifier, r.title, r.language, r.interaction, str(r.content["stem"]),
            tuple((str(a), str(b)) for a, b in r.content.get("options", [])),
            tuple(str(c) for c in r.content["correct"]), tuple(r.standard_codes),
            r.content.get("framework")) for r in rows])

    def export_engine_items(self, actor: Actor, version_ids: Sequence[UUID]) -> bytes:
        """Published engine items, with keys and their standards: Rasikh staff only."""
        if not actor.is_staff:
            raise NotFound
        std = SqlStandardsService(self.db)
        fws = {f.id: f.code for f in std.frameworks()}
        items: list[qti.QtiItemData] = []
        for vid in dict.fromkeys(version_ids):
            qv = qb.get_version(self.db, vid)
            if qv is None or qv.status != "published":
                raise NotFound
            standards = std.standards_for_item(qv.id)
            fw_code = fws.get(standards[0].framework_id) if standards else None
            codes = [s.code for s in standards if fws.get(s.framework_id) == fw_code]
            try:
                items.append(qti.from_engine(qv.question_id, qv.version, qv.answer_type,
                                             qv.content, codes, fw_code))
            except qti.QtiError as exc:
                raise Refused(str(exc)) from exc
        return qti.package(items)

    @staticmethod
    def item_view(item: QtiItem, with_key: bool) -> dict[str, Any]:
        content = dict(item.content)
        if not with_key:
            content.pop("correct", None)
        return {"id": str(item.id), "identifier": item.identifier, "title": item.title,
                "language": item.language, "interaction": item.interaction,
                "content": content, "standard_codes": item.standard_codes,
                "status": item.status}
