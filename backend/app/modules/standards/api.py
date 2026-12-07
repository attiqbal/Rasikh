"""Read-only admin view of the standards (Rasikh staff only). No writes: frameworks change
only through the importer, so every change is a reviewed file in content/standards/."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import Principal, check_origin, current_principal, get_db
from app.modules.standards.provenance import label_for
from app.modules.standards.service import Framework, SqlStandardsService
from app.modules.standards.subjects import SUBJECTS

router = APIRouter(prefix="/api/v1/admin/standards", tags=["standards"],
                   dependencies=[Depends(check_origin)])

UNVERIFIED_LABEL = ("Wording extracted by machine from the source PDF; check it against the "
                    "original before quoting it as official.")


def get_standards(db: Annotated[Session, Depends(get_db)]) -> SqlStandardsService:
    return SqlStandardsService(db)


def admin(who: Annotated[Principal, Depends(current_principal)]) -> Principal:
    if who.user.role != "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Rasikh staff only")
    return who


Svc = Annotated[SqlStandardsService, Depends(get_standards)]
Admin = Annotated[Principal, Depends(admin)]


def _fw(f: Framework) -> dict[str, Any]:
    subject = SUBJECTS.get(f.subject)
    return {"code": f.code, "subject": f.subject, "provenance": f.provenance.value,
            "source": f.source_ref, "text_status": f.text_status, "language": f.language,
            "subject_status": subject.status.value if subject else None,
            "label": label_for(f.provenance) or
            (UNVERIFIED_LABEL if f.text_status == "machine_extracted" else None)}


def _framework_or_404(svc: SqlStandardsService, code: str) -> Framework:
    f = svc.framework(code)
    if f is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No such framework")
    return f


@router.get("")
def frameworks(_: Admin, svc: Svc) -> dict[str, Any]:
    return {"frameworks": [_fw(f) for f in svc.frameworks()]}


@router.get("/subjects")
def subjects(_: Admin) -> dict[str, Any]:
    """Every subject Rasikh knows, and whether official standards are loaded for it."""
    return {"subjects": [{"code": s.code, "name_ar": s.name_ar, "name_en": s.name_en,
                          "framework": s.framework, "status": s.status.value,
                          "tracks": list(s.tracks)} for s in SUBJECTS.values()]}


@router.get("/{code}/coverage")
def coverage(code: str, _: Admin, svc: Svc) -> dict[str, Any]:
    f = _framework_or_404(svc, code)
    return {"framework": _fw(f), "grades": [
        {"grade": c.grade, "stream": c.stream, "standards": c.standards,
         "with_published_items": c.with_items} for c in svc.coverage_by_grade(f.id)]}


@router.get("/{code}/standards")
def standards(code: str, _: Admin, svc: Svc, grade: Annotated[int, Query(ge=0, le=12)],
              stream: Annotated[str | None,
                                Query(pattern="^(literary|scientific|technical)$")] = None,
              ) -> dict[str, Any]:
    f = _framework_or_404(svc, code)
    rows = svc.standards_for(f.id, grade, stream)
    return {"framework": _fw(f), "grade": grade, "stream": stream, "standards": [
        {"code": s.code, "domain": s.domain, "stream": s.stream, "text_ar": s.title_ar,
         "text_en": s.title_en, "weight": s.weight} for s in rows]}


@router.get("/{code}/standards/{standard_code}")
def standard(code: str, standard_code: str, _: Admin, svc: Svc) -> dict[str, Any]:
    f = _framework_or_404(svc, code)
    s = svc.standard(f.id, standard_code)
    if s is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No such standard")
    return {"framework": _fw(f), "code": s.code, "grade": s.grade, "stream": s.stream,
            "domain": s.domain, "text_ar": s.title_ar, "text_en": s.title_en,
            "weight": s.weight, "competencies": list(svc.competencies(s.id)),
            "outcomes": [{"code": c, "text_ar": t} for c, t in svc.outcomes(s.id)],
            "prerequisites": [p.code for p in svc.prerequisites(s.id)]}
