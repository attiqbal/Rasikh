"""Library service (B2): the only way other modules and the API use the resource library.

Rules this service keeps (each has a test):
- Folders are the school's, one class's, or one teacher's own. School folders: any staff member
  of that school. Class folders: that class's staff and the school's leaders. Personal folders:
  their owner only. Pupils see only resources marked visible in their class's folders, when
  `library.pupils_see_resources` is on; anything else answers "not found".
- Content changes make a new version; versions are never changed. Lessons pin a version.
- Resources carry Qatar standard tags (design rule 1); unknown standard ids are refused.
- Files go only to B0's Doha-region store; until it is connected, file uploads are refused and
  links and texts still work. Links must be https.
- Search is search-v1 (search.py), over what the caller may see.
- Creating calls are idempotent (client keys); the clock is the caller's server time.
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import and_, false, func, or_, select
from sqlalchemy.orm import Session

from app.modules.contracts.files import FileError, FileScope, FileStore, file_store
from app.modules.contracts.standards_tags import StandardTag, TagStore, tag_store
from app.modules.library import cross_tags, search
from app.modules.library.access import Access, Forbidden, NotFound, Refused
from app.modules.library.models import (
    BODY_MAX,
    DESCRIPTION_MAX,
    KINDS,
    LANGUAGES,
    NAME_MAX,
    NOTE_MAX,
    TITLE_MAX,
    URL_MAX,
    Folder,
    Resource,
    ResourceVersion,
)
from app.modules.library.ports import Directory
from app.modules.standards.service import SqlStandardsService
from app.modules.tenancy.query import scoped

MAX_FILE_BYTES = 50 * 1024 * 1024
ALLOWED_TYPES = frozenset({
    "application/pdf", "image/png", "image/jpeg", "image/webp", "image/gif", "text/plain",
    "audio/mpeg", "audio/mp4", "video/mp4",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
})
MAX_TAGS = 20
FILE_SCOPES = {"school": FileScope.SCHOOL, "class": FileScope.CLASS,
               "personal": FileScope.PRIVATE}
MAX_FOLDER_DEPTH = 6
PAGE_MAX = 100
TAG_KIND = "b2.resource"
FILE_PURPOSE = "b2.resource"

__all__ = ["Forbidden", "LibraryService", "NotFound", "Refused", "Upload"]


@dataclass(frozen=True)
class Upload:
    name: str
    content_type: str
    data: bytes


@dataclass
class LibraryService:
    db: Session
    directory: Directory
    standards: SqlStandardsService

    @property
    def access(self) -> Access:
        return Access(self.directory)

    @property
    def files(self) -> FileStore:
        return file_store(self.db)

    @property
    def tags(self) -> TagStore:
        return tag_store(self.db)

    # ---- folders ---------------------------------------------------------------------------

    def _folder_any(self, folder_id: UUID) -> Folder:
        f = self.db.get(Folder, folder_id)
        if f is None:
            raise NotFound("folder")
        return f

    def _folder(self, folder_id: UUID) -> Folder:
        f = self.db.get(Folder, folder_id)
        if f is None or f.archived_at is not None:
            raise NotFound("folder")
        return f

    def can_read_folder(self, actor_id: UUID, f: Folder) -> bool:
        a = self.access
        if f.scope == "personal":
            return f.owner_id == actor_id
        if f.scope == "school":
            return a.is_staff(actor_id, f.organisation_id)
        return f.class_id is not None and a.teaches(actor_id, a.school_class(f.class_id))

    def can_write_folder(self, actor_id: UUID, f: Folder) -> bool:
        return self.can_read_folder(actor_id, f)

    def readable_folder(self, actor_id: UUID, folder_id: UUID) -> Folder:
        f = self._folder(folder_id)
        if not self.can_read_folder(actor_id, f):
            raise NotFound("folder")
        return f

    def create_folder(self, actor_id: UUID, organisation_id: UUID, *, scope: str, name: str,
                      client_key: str, class_id: UUID | None = None,
                      parent_id: UUID | None = None) -> Folder:
        a = self.access
        a.require_staff(actor_id, organisation_id)
        name = " ".join(name.split())
        if not 1 <= len(name) <= NAME_MAX:
            raise Refused("a folder name is 1 to 120 characters")
        old = self.db.scalar(select(Folder).where(Folder.organisation_id == organisation_id,
                                                  Folder.client_key == client_key))
        if old is not None:
            if old.created_by != actor_id:
                raise Refused("this request key was already used")
            return old
        if scope == "class":
            if class_id is None:
                raise Refused("a class folder needs its class")
            c = a.require_class_staff(actor_id, class_id)
            if c.organisation_id != organisation_id:
                raise NotFound("class")
        elif scope in ("school", "personal"):
            if class_id is not None:
                raise Refused("only class folders name a class")
        else:
            raise Refused("scope is school, class or personal")
        if parent_id is not None:
            parent = self.readable_folder(actor_id, parent_id)
            if (parent.organisation_id, parent.scope, parent.class_id) != (
                    organisation_id, scope, class_id) or (
                    scope == "personal" and parent.owner_id != actor_id):
                raise Refused("a sub-folder stays in its parent's space")
            if self._depth(parent) + 1 >= MAX_FOLDER_DEPTH:
                raise Refused("folders nest at most six deep")
        f = Folder(organisation_id=organisation_id, scope=scope, class_id=class_id,
                   owner_id=actor_id if scope == "personal" else None, parent_id=parent_id,
                   name=name, client_key=client_key, created_by=actor_id)
        self.db.add(f)
        self.db.flush()
        return f

    def _depth(self, f: Folder) -> int:
        depth, cur = 0, f
        while cur.parent_id is not None:
            depth += 1
            cur = self.db.get(Folder, cur.parent_id)  # type: ignore[assignment]
        return depth

    def folders(self, actor_id: UUID, organisation_id: UUID,
                class_id: UUID | None = None) -> list[Folder]:
        """The folders the caller may see in a school (or only one class's)."""
        self.access.require_staff(actor_id, organisation_id)
        stmt = scoped(select(Folder), Folder.organisation_id, {organisation_id}).where(
            Folder.archived_at.is_(None))
        if class_id is not None:
            stmt = stmt.where(Folder.scope == "class", Folder.class_id == class_id)
        rows = self.db.scalars(stmt.order_by(Folder.scope, Folder.name)).all()
        return [f for f in rows if self.can_read_folder(actor_id, f)]

    def rename_folder(self, actor_id: UUID, folder_id: UUID, name: str) -> Folder:
        f = self.readable_folder(actor_id, folder_id)
        name = " ".join(name.split())
        if not 1 <= len(name) <= NAME_MAX:
            raise Refused("a folder name is 1 to 120 characters")
        f.name = name
        self.db.flush()
        return f

    def archive_folder(self, actor_id: UUID, folder_id: UUID, now: datetime) -> Folder:
        f = self.readable_folder(actor_id, folder_id)
        if f.scope == "school" and not (f.created_by == actor_id
                                        or self.access.is_leader(actor_id, f.organisation_id)):
            raise Forbidden("only its creator or a school leader archives a school folder")
        live = self.db.scalar(select(func.count()).select_from(Resource).where(
            Resource.folder_id == f.id, Resource.archived_at.is_(None)))
        kids = self.db.scalar(select(func.count()).select_from(Folder).where(
            Folder.parent_id == f.id, Folder.archived_at.is_(None)))
        if live or kids:
            raise Refused("move or archive what is inside the folder first")
        f.archived_at = now
        self.db.flush()
        return f

    # ---- resources: reading ----------------------------------------------------------------

    def _resource(self, resource_id: UUID) -> Resource:
        r = self.db.get(Resource, resource_id)
        if r is None:
            raise NotFound("resource")
        return r

    def readable(self, actor_id: UUID, resource_id: UUID) -> Resource:
        """A resource the caller (staff) may read; archived ones stay readable to staff, since
        published lessons may point at them."""
        r = self._resource(resource_id)
        f = self.db.get(Folder, r.folder_id)
        if f is None or not self.can_read_folder(actor_id, f):
            raise NotFound("resource")
        return r

    def _editable(self, actor_id: UUID, resource_id: UUID) -> Resource:
        r = self.readable(actor_id, resource_id)
        if r.archived_at is not None:
            raise Refused("the resource is archived")
        f = self._folder_any(r.folder_id)
        if f.scope == "school" and not (r.created_by == actor_id or self.access.is_leader(
                actor_id, r.organisation_id)):
            raise Forbidden("only its author or a school leader changes a school resource")
        return r

    def versions(self, resource_id: UUID) -> list[ResourceVersion]:
        return list(self.db.scalars(select(ResourceVersion).where(
            ResourceVersion.resource_id == resource_id).order_by(ResourceVersion.number)))

    def version(self, resource_id: UUID, number: int | None = None) -> ResourceVersion:
        r = self._resource(resource_id)
        n = r.latest_version if number is None else number
        v = self.db.scalar(select(ResourceVersion).where(
            ResourceVersion.resource_id == resource_id, ResourceVersion.number == n))
        if v is None:
            raise NotFound("version")
        return v

    def tags_to_ids(self, tags: Iterable[StandardTag]) -> list[UUID]:
        """Standard ids for B0 tags (framework id and code); unknown tags are skipped."""
        out = []
        for t in tags:
            s = self.standards.standard(t.framework_id, t.standard_code)
            if s is not None:
                out.append(s.id)
        return out

    def ids_to_tags(self, standard_ids: Iterable[UUID]) -> list[StandardTag]:
        by_id = self.standards.standards_by_id(standard_ids)
        return sorted(StandardTag(s.framework_id, s.code) for s, _ in by_id.values())

    def standard_ids(self, resource_ids: Iterable[UUID]) -> dict[UUID, list[UUID]]:
        store = self.tags
        return {rid: self.tags_to_ids(store.tags_for(TAG_KIND, rid))
                for rid in dict.fromkeys(resource_ids)}

    def open(self, actor_id: UUID, resource_id: UUID,
             number: int | None = None) -> dict[str, Any]:
        """The content of a version, for staff who may read the resource."""
        self.readable(actor_id, resource_id)
        return self.content(self.version(resource_id, number))

    def content(self, v: ResourceVersion) -> dict[str, Any]:
        """What a reader gets: a short-lived signed URL for a file, the link, or the text."""
        out: dict[str, Any] = {"resource_id": str(v.resource_id), "version": v.number}
        if v.file_id is not None:
            out |= {"kind": "file", "file_name": v.file_name, "content_type": v.content_type,
                    "size_bytes": v.size_bytes,
                    "url": self.files.get_signed_url(v.file_id,
                                                     organisation_id=v.organisation_id,
                                                     download_name=v.file_name)}
        elif v.url is not None:
            out |= {"kind": "link", "url": v.url}
        else:
            out |= {"kind": "text", "body": v.body}
        return out

    # ---- resources: writing ----------------------------------------------------------------

    def _check_standards(self, standard_ids: Sequence[UUID]) -> list[UUID]:
        ids = list(dict.fromkeys(standard_ids))
        if len(ids) > MAX_TAGS:
            raise Refused("at most 20 standard tags")
        found = {s.id for s in self.standards.by_ids(ids)}
        if missing := [i for i in ids if i not in found]:
            raise Refused(f"unknown standard {missing[0]}")
        return ids

    def _tag(self, r: Resource, ids: Sequence[UUID]) -> None:
        self.tags.tag_object(TAG_KIND, r.id, self.ids_to_tags(ids),
                             organisation_id=r.organisation_id)

    @staticmethod
    def _cross(codes: Sequence[str]) -> list[str]:
        try:
            return cross_tags.check(list(codes))
        except ValueError as e:
            raise Refused(str(e)) from None

    def _index(self, r: Resource, ids: Sequence[UUID], body: str | None = None) -> None:
        codes = [s.code for s in self.standards.by_ids(ids)]
        text = search.document_text(r.title, r.description, " ".join(codes),
                                    (body or "")[:4000])
        r.search_document = search.document_vector(text)
        r.search_method = search.METHOD_VERSION

    @staticmethod
    def _check_details(title: str, description: str | None, language: str,
                       grade_min: int | None, grade_max: int | None) -> str:
        title = " ".join(title.split())
        if not 1 <= len(title) <= TITLE_MAX:
            raise Refused("a title is 1 to 200 characters")
        if description is not None and len(description) > DESCRIPTION_MAX:
            raise Refused("a description is at most 2,000 characters")
        if language not in LANGUAGES:
            raise Refused("language is ar, en or both")
        for g in (grade_min, grade_max):
            if g is not None and not 0 <= g <= 12:
                raise Refused("grades are 0 (KG) to 12")
        if grade_min is not None and grade_max is not None and grade_min > grade_max:
            raise Refused("the lowest grade comes first")
        return title

    def _content(self, r: Resource, kind: str, *, url: str | None, body: str | None,
                 file: Upload | None, actor_id: UUID, scope: str,
                 replaces: UUID | None = None) -> dict[str, Any]:
        given = [x for x in (url, body, file) if x is not None]
        if len(given) != 1:
            raise Refused("give exactly one of a file, a link or a text")
        if kind == "link":
            if url is None or not url.startswith("https://") or len(url) > URL_MAX \
                    or any(c.isspace() for c in url):
                raise Refused("a link is one https:// address")
            return {"url": url}
        if kind == "text":
            if body is None or not body.strip() or len(body) > BODY_MAX:
                raise Refused("a text is 1 to 20,000 characters")
            return {"body": body}
        if file is None:
            raise Refused("a file resource needs a file")
        if file.content_type not in ALLOWED_TYPES:
            raise Refused("this file type is not accepted")
        if not file.data or len(file.data) > MAX_FILE_BYTES:
            raise Refused("files are up to 50 MB")
        name = file.name.replace("/", "_").replace("\\", "_")[:255] or "file"
        try:
            stored = self.files.put(organisation_id=r.organisation_id, owner_id=actor_id,
                                    filename=name, content_type=file.content_type,
                                    data=file.data, scope=FILE_SCOPES[scope],
                                    purpose=FILE_PURPOSE, replaces=replaces)
        except FileError as e:
            raise Refused(str(e)) from None
        return {"file_id": stored.id, "file_name": name, "content_type": file.content_type,
                "size_bytes": stored.size, "sha256": stored.sha256}

    def add_resource(self, actor_id: UUID, folder_id: UUID, *, kind: str, title: str,
                     language: str, client_key: str, now: datetime,
                     description: str | None = None, subject: str | None = None,
                     grade_min: int | None = None, grade_max: int | None = None,
                     standard_ids: Sequence[UUID] = (), cross_tag_codes: Sequence[str] = (),
                     pupil_visible: bool = False, url: str | None = None,
                     body: str | None = None, file: Upload | None = None) -> Resource:
        f = self.readable_folder(actor_id, folder_id)
        old = self.db.scalar(select(Resource).where(
            Resource.organisation_id == f.organisation_id, Resource.client_key == client_key))
        if old is not None:
            if old.created_by != actor_id or old.folder_id != folder_id:
                raise Refused("this request key was already used")
            return old
        if kind not in KINDS:
            raise Refused("kind is file, link or text")
        if pupil_visible and f.scope != "class":
            raise Refused("only resources in a class folder can be shown to pupils")
        title = self._check_details(title, description, language, grade_min, grade_max)
        ids = self._check_standards(standard_ids)
        cross = self._cross(cross_tag_codes)
        r = Resource(organisation_id=f.organisation_id, folder_id=f.id, kind=kind, title=title,
                     cross_tags=cross,
                     description=description, language=language, subject=subject,
                     grade_min=grade_min, grade_max=grade_max, pupil_visible=pupil_visible,
                     latest_version=1, client_key=client_key, created_by=actor_id,
                     updated_at=now, search_method=search.METHOD_VERSION)
        content = self._content(r, kind, url=url, body=body, file=file, actor_id=actor_id,
                                scope=f.scope)
        self._index(r, ids, body)
        self.db.add(r)
        self.db.flush()
        self.db.add(ResourceVersion(organisation_id=r.organisation_id, resource_id=r.id,
                                    number=1, client_key=client_key, created_by=actor_id,
                                    **content))
        self._tag(r, ids)
        self.db.flush()
        return r

    def add_version(self, actor_id: UUID, resource_id: UUID, *, client_key: str,
                    now: datetime, note: str | None = None, url: str | None = None,
                    body: str | None = None, file: Upload | None = None) -> ResourceVersion:
        old = self.db.scalar(select(ResourceVersion).where(
            ResourceVersion.resource_id == resource_id, ResourceVersion.client_key == client_key))
        if old is not None:
            self.readable(actor_id, resource_id)
            if old.created_by != actor_id:
                raise Refused("this request key was already used")
            return old
        r = self._editable(actor_id, resource_id)
        if note is not None and len(note) > NOTE_MAX:
            raise Refused("a version note is at most 300 characters")
        f = self._folder_any(r.folder_id)
        prev = self.version(r.id)
        content = self._content(r, r.kind, url=url, body=body, file=file, actor_id=actor_id,
                                scope=f.scope, replaces=prev.file_id)
        r.latest_version += 1
        r.updated_at = now
        if r.kind == "text":
            self._index(r, self.standard_ids([r.id])[r.id], body)
        v = ResourceVersion(organisation_id=r.organisation_id, resource_id=r.id,
                            number=r.latest_version, client_key=client_key, note=note,
                            created_by=actor_id, **content)
        self.db.add(v)
        self.db.flush()
        return v

    def update_details(self, actor_id: UUID, resource_id: UUID, *, title: str,
                       language: str, now: datetime, description: str | None = None,
                       subject: str | None = None, grade_min: int | None = None,
                       grade_max: int | None = None, standard_ids: Sequence[UUID] = (),
                       cross_tag_codes: Sequence[str] = (),
                       pupil_visible: bool = False) -> Resource:
        """Change what describes a resource (title, tags, grades, visibility). Its content is
        changed only by adding a version."""
        r = self._editable(actor_id, resource_id)
        f = self._folder_any(r.folder_id)
        if pupil_visible and f.scope != "class":
            raise Refused("only resources in a class folder can be shown to pupils")
        r.title = self._check_details(title, description, language, grade_min, grade_max)
        ids = self._check_standards(standard_ids)
        r.cross_tags = self._cross(cross_tag_codes)
        r.description, r.language, r.subject = description, language, subject
        r.grade_min, r.grade_max, r.pupil_visible, r.updated_at = (grade_min, grade_max,
                                                                   pupil_visible, now)
        body = self.version(r.id).body if r.kind == "text" else None
        self._index(r, ids, body)
        self._tag(r, ids)
        self.db.flush()
        return r

    def move(self, actor_id: UUID, resource_id: UUID, folder_id: UUID,
             now: datetime) -> Resource:
        r = self._editable(actor_id, resource_id)
        f = self.readable_folder(actor_id, folder_id)
        if f.organisation_id != r.organisation_id:
            raise NotFound("folder")
        r.folder_id = f.id
        if f.scope != "class":
            r.pupil_visible = False
        r.updated_at = now
        self.db.flush()
        return r

    def archive(self, actor_id: UUID, resource_id: UUID, now: datetime) -> Resource:
        """Archive (not delete): published lessons that pinned a version keep working."""
        r = self._editable(actor_id, resource_id)
        r.archived_at, r.pupil_visible = now, False
        self.db.flush()
        return r

    # ---- search ----------------------------------------------------------------------------

    def _visible_folder_ids(self, actor_id: UUID, organisation_id: UUID) -> list[UUID]:
        return [f.id for f in self.folders(actor_id, organisation_id)]

    def search(self, actor_id: UUID, organisation_id: UUID, query: str = "", *,
               folder_id: UUID | None = None, subject: str | None = None,
               grade: int | None = None, standard_id: UUID | None = None,
               language: str | None = None, kind: str | None = None,
               cross_tag: str | None = None, limit: int = 30, offset: int = 0) -> list[Resource]:
        """Resources the caller may see, newest first, or best match first with a query."""
        folders = self._visible_folder_ids(actor_id, organisation_id)
        if folder_id is not None:
            folders = [f for f in folders if f == folder_id]
        stmt = scoped(
            select(Resource), Resource.organisation_id, {organisation_id}).where(
            Resource.archived_at.is_(None),
            Resource.folder_id.in_(folders) if folders else false())
        if subject:
            stmt = stmt.where(Resource.subject == subject)
        if grade is not None:
            stmt = stmt.where(or_(Resource.grade_min.is_(None), Resource.grade_min <= grade),
                              or_(Resource.grade_max.is_(None), Resource.grade_max >= grade))
        if language:
            stmt = stmt.where(Resource.language.in_((language, "both")))
        if kind:
            stmt = stmt.where(Resource.kind == kind)
        if standard_id is not None:
            tags = self.ids_to_tags([standard_id])
            tagged = self.tags.objects_tagged(TAG_KIND, tags[0],
                                              organisation_id=organisation_id) if tags else []
            stmt = stmt.where(Resource.id.in_(tagged) if tagged else false())
        if cross_tag:
            stmt = stmt.where(Resource.cross_tags.contains([cross_tag]))
        words = search.query_words(query)
        if words:
            stmt = stmt.where(search.matches(Resource.__table__.c.search_document, words))
            rank = func.ts_rank(Resource.search_document,
                                func.to_tsquery(search._cfg("simple"),
                                                " | ".join(f"{w}:*" for w in words
                                                           if w.isalnum() or "_" in w) or "x"))
            stmt = stmt.order_by(rank.desc(), Resource.updated_at.desc())
        else:
            stmt = stmt.order_by(Resource.updated_at.desc())
        return list(self.db.scalars(stmt.limit(min(limit, PAGE_MAX)).offset(max(offset, 0))))

    # ---- pupils ----------------------------------------------------------------------------

    def class_resources_for_pupil(self, pupil_id: UUID, class_id: UUID) -> list[Resource]:
        """Resources marked visible in the pupil's class folders (setting permitting)."""
        c = self.access.require_pupil(pupil_id, class_id)
        if not self.access.on("library.pupils_see_resources", class_id):
            return []
        stmt = scoped(select(Resource), Resource.organisation_id, {c.organisation_id}).join(
            Folder, Folder.id == Resource.folder_id).where(
            and_(Folder.scope == "class", Folder.class_id == class_id,
                 Folder.archived_at.is_(None)),
            Resource.pupil_visible.is_(True), Resource.archived_at.is_(None))
        return list(self.db.scalars(stmt.order_by(Resource.title)))

    def open_for_pupil(self, pupil_id: UUID, class_id: UUID,
                       resource_id: UUID) -> dict[str, Any]:
        if resource_id not in {r.id for r in self.class_resources_for_pupil(pupil_id, class_id)}:
            raise NotFound("resource")
        return self.content(self.version(resource_id))

    # ---- for lessons (internal: lessons authorises its own callers) -------------------------

    def check_attachable(self, actor_id: UUID, organisation_id: UUID,
                         resource_ids: Sequence[UUID]) -> list[Resource]:
        """Resources a lesson author may attach: readable by them, in the same school, live."""
        out = []
        for rid in dict.fromkeys(resource_ids):
            try:
                r = self.readable(actor_id, rid)
            except NotFound:
                raise Refused(f"resource {rid} cannot be attached") from None
            if r.organisation_id != organisation_id or r.archived_at is not None:
                raise Refused(f"resource {rid} cannot be attached")
            out.append(r)
        return out

    def pinned_content(self, resource_id: UUID, number: int) -> dict[str, Any]:
        return self.content(self.version(resource_id, number))

    def summaries(self, pins: Sequence[tuple[UUID, int]]) -> list[dict[str, Any]]:
        out = []
        for rid, n in pins:
            r = self._resource(rid)
            out.append({"id": str(r.id), "title": r.title, "kind": r.kind,
                        "language": r.language, "version": n,
                        "latest_version": r.latest_version})
        return out


def folder_json(f: Folder) -> dict[str, Any]:
    return {"id": str(f.id), "scope": f.scope, "name": f.name,
            "class_id": str(f.class_id) if f.class_id else None,
            "parent_id": str(f.parent_id) if f.parent_id else None,
            "mine": None}


def resource_json(r: Resource, standard_ids: Sequence[UUID] = (), *,
                  labels: dict[str, dict[str, Any]] | None = None) -> dict[str, Any]:
    return {"id": str(r.id), "folder_id": str(r.folder_id), "kind": r.kind, "title": r.title,
            "description": r.description, "language": r.language, "subject": r.subject,
            "grade_min": r.grade_min, "grade_max": r.grade_max,
            "pupil_visible": r.pupil_visible, "latest_version": r.latest_version,
            "cross_tags": cross_tags.labels(list(r.cross_tags or [])),
            "standards": [{"id": str(s), **(labels or {}).get(str(s), {})}
                          for s in standard_ids],
            "untagged": not standard_ids,
            "updated_at": r.updated_at.isoformat(), "archived": r.archived_at is not None}


def pupil_resource_json(r: Resource) -> dict[str, Any]:
    return {"id": str(r.id), "kind": r.kind, "title": r.title, "description": r.description,
            "language": r.language}


def version_json(v: ResourceVersion) -> dict[str, Any]:
    return {"number": v.number, "note": v.note, "file_name": v.file_name,
            "content_type": v.content_type, "size_bytes": v.size_bytes,
            "created_at": v.created_at.isoformat() if v.created_at else None}
