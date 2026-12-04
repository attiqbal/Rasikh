"""HTTP API of billing: the public package list, a student's packages and codes, and Admin."""

from datetime import date
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import (
    Principal,
    check_origin,
    client_key,
    current_principal,
    get_db,
    get_identity,
    get_limiter,
    limit,
)
from app.config import Settings, get_settings
from app.core import idempotency
from app.core.ratelimit import RateLimiter
from app.modules.billing import service as bs
from app.modules.billing import siblings
from app.modules.billing.service import BillingService
from app.modules.identity import service as identity_service
from app.modules.identity.service import IdentityService

router = APIRouter(prefix="/api/v1", tags=["packages"], dependencies=[Depends(check_origin)])
Me = Annotated[Principal, Depends(current_principal)]


def get_billing(db: Annotated[Session, Depends(get_db)],
                identity: Annotated[IdentityService, Depends(get_identity)]) -> BillingService:
    return BillingService(db, identity)


Billing = Annotated[BillingService, Depends(get_billing)]


def _errors(exc: Exception) -> HTTPException:
    if isinstance(exc, (identity_service.NotFound, bs.NotFound)):
        return HTTPException(404, "Not found")
    if isinstance(exc, bs.Forbidden):
        return HTTPException(403, "Admin only")
    if isinstance(exc, bs.BadRequest):
        return HTTPException(409, str(exc))
    raise exc


Slug = Annotated[str, Field(pattern=r"^[a-z0-9_]{2,40}$")]


class CodeIn(BaseModel):
    code: Annotated[str, Field(min_length=1, max_length=40)]
    package_id: Slug


class PackageIn(BaseModel):
    id: Slug
    kind: Literal["free", "plan", "addon"]
    name: Annotated[str, Field(min_length=1, max_length=60)]
    label: Annotated[str, Field(max_length=40)] = ""
    summary: Annotated[str, Field(max_length=200)] = ""
    price_cents: Annotated[int, Field(ge=0, le=1_000_000)]
    access_days: Annotated[int | None, Field(ge=1, le=3650)] = None
    features: list[str] = []
    bullets: Annotated[list[Annotated[str, Field(max_length=120)]], Field(max_length=12)] = []
    highlight: bool = False
    active: bool = True
    sort: Annotated[int, Field(ge=0, le=999)] = 0


class PackagesIn(BaseModel):
    packages: Annotated[list[PackageIn], Field(min_length=1, max_length=40)]


class VoucherIn(BaseModel):
    code: Annotated[str, Field(max_length=40)] = ""
    kind: Literal["percent", "amount"]
    value: Annotated[int, Field(ge=1, le=1_000_000)]
    package_ids: list[str] = []
    starts_on: date | None = None
    ends_on: date | None = None
    max_uses: Annotated[int, Field(ge=0, le=1_000_000)] = 0
    note: Annotated[str, Field(max_length=120)] = ""
    active: bool = True


class SiblingsIn(BaseModel):
    percent: Annotated[int, Field(ge=0, le=siblings.MAX_PERCENT)]


class GiveIn(BaseModel):
    package_id: Slug


# ---------------------------------------------------------------------- public
@router.get("/packages")
def list_packages(billing: Billing,
                  settings: Annotated[Settings, Depends(get_settings)]) -> dict[str, Any]:
    """The Packages page. Public: no sign-in needed to see what is offered."""
    return {"packages": [bs.package_dict(p) for p in billing.packages()], "currency": "USD",
            "payments": "on" if settings.stripe_secret_key else "off",
            "siblings_discount_percent": siblings.percent(billing.db)}


def _code_limits(request: Request, limiter: RateLimiter, who: Principal) -> None:
    """Codes can be guessed, so both code endpoints share a small allowance per account and per
    address."""
    limit(request, limiter, "code-user", str(who.user.id), 10, 900)
    limit(request, limiter, "code-ip", client_key(request), 40, 900)


def _code_failed(request: Request, limiter: RateLimiter, who: Principal, exc: Exception) -> None:
    """Every wrong code counts again, so a run of guesses is shut off for the hour."""
    if isinstance(exc, bs.BadRequest) and "know that code" in str(exc):
        limit(request, limiter, "code-wrong", str(who.user.id), 5, 3600)


@router.post("/packages/check-code")
def check_code(body: CodeIn, request: Request, who: Me, billing: Billing,
               limiter: Annotated[RateLimiter, Depends(get_limiter)]) -> dict[str, Any]:
    _code_limits(request, limiter, who)
    try:
        return billing.quote(body.code, body.package_id).as_dict()
    except bs.BadRequest as exc:
        _code_failed(request, limiter, who, exc)
        raise _errors(exc) from exc


# --------------------------------------------------------------------- student
@router.get("/students/{student_id}/packages")
def student_packages(student_id: UUID, who: Me, billing: Billing) -> dict[str, Any]:
    try:
        return billing.student_packages(who.user, student_id)
    except Exception as exc:
        raise _errors(exc) from exc


@router.post("/students/{student_id}/redeem")
def redeem(student_id: UUID, body: CodeIn, request: Request, who: Me, billing: Billing,
           response: Response,
           limiter: Annotated[RateLimiter, Depends(get_limiter)]) -> dict[str, Any]:
    _code_limits(request, limiter, who)
    try:
        grant, created = billing.redeem(who.user, student_id, body.code, body.package_id)
    except Exception as exc:
        _code_failed(request, limiter, who, exc)
        raise _errors(exc) from exc
    response.status_code = 201 if created else 200
    return grant


# ----------------------------------------------------------------------- admin
@router.get("/admin/overview")
def admin_overview(who: Me, billing: Billing) -> dict[str, Any]:
    try:
        return billing.overview(who.user)
    except Exception as exc:
        raise _errors(exc) from exc


@router.get("/admin/packages")
def admin_packages(who: Me, billing: Billing) -> dict[str, Any]:
    try:
        billing.overview(who.user)  # admin check
    except Exception as exc:
        raise _errors(exc) from exc
    return {"packages": [bs.package_dict(p) for p in billing.packages(True)],
            "features": bs.FEATURES}


@router.put("/admin/packages")
def admin_save_packages(body: PackagesIn, who: Me, billing: Billing) -> dict[str, Any]:
    """Saving the same list twice gives the same result (invariant 6)."""
    try:
        saved = billing.save_packages(who.user, [p.model_dump() for p in body.packages])
    except Exception as exc:
        raise _errors(exc) from exc
    return {"packages": [bs.package_dict(p) for p in saved], "features": bs.FEATURES}


@router.get("/admin/siblings-discount")
def admin_siblings(who: Me, billing: Billing) -> dict[str, Any]:
    try:
        return billing.siblings_discount(who.user)
    except Exception as exc:
        raise _errors(exc) from exc


@router.put("/admin/siblings-discount")
def admin_set_siblings(body: SiblingsIn, who: Me, billing: Billing) -> dict[str, Any]:
    """The percent off for the second and later student of a family; 0 switches it off. Saving
    the same percent twice gives the same result (invariant 6)."""
    try:
        return billing.set_siblings_discount(who.user, body.percent)
    except Exception as exc:
        raise _errors(exc) from exc


@router.get("/admin/vouchers")
def admin_vouchers(who: Me, billing: Billing) -> dict[str, Any]:
    try:
        return {"vouchers": billing.vouchers(who.user)}
    except Exception as exc:
        raise _errors(exc) from exc


@router.post("/admin/vouchers", status_code=201)
def admin_create_voucher(body: VoucherIn, who: Me, billing: Billing) -> dict[str, Any]:
    """A second create with the same code is refused, so a double click makes one code."""
    try:
        return billing.create_voucher(who.user, body.model_dump())
    except Exception as exc:
        raise _errors(exc) from exc


@router.put("/admin/vouchers/{voucher_id}")
def admin_update_voucher(voucher_id: UUID, body: VoucherIn, who: Me,
                         billing: Billing) -> dict[str, Any]:
    try:
        return billing.update_voucher(who.user, voucher_id, body.model_dump())
    except Exception as exc:
        raise _errors(exc) from exc


@router.delete("/admin/vouchers/{voucher_id}", status_code=204)
def admin_delete_voucher(voucher_id: UUID, who: Me, billing: Billing) -> Response:
    try:
        billing.delete_voucher(who.user, voucher_id)
    except bs.NotFound:
        pass  # already gone: deleting twice is fine (invariant 6)
    except Exception as exc:
        raise _errors(exc) from exc
    return Response(status_code=204)


@router.get("/admin/students")
def admin_students(who: Me, billing: Billing,
                   q: Annotated[str, Query(max_length=100)] = "",
                   limit: Annotated[int, Query(ge=1, le=100)] = 50,
                   offset: Annotated[int, Query(ge=0, le=100_000)] = 0) -> dict[str, Any]:
    try:
        return {"accounts": billing.students(who.user, q, limit, offset)}
    except Exception as exc:
        raise _errors(exc) from exc


@router.post("/admin/students/{student_id}/packages")
def admin_give(student_id: UUID, body: GiveIn, who: Me, billing: Billing, response: Response,
               db: Annotated[Session, Depends(get_db)],
               idempotency_key: Annotated[str, Header(min_length=8, max_length=128)]
               ) -> dict[str, Any]:
    """Give a student a package by hand. The Idempotency-Key makes a double click give it once."""

    def action() -> tuple[int, dict[str, Any]]:
        return 201, billing.give(who.user, student_id, body.package_id)

    try:
        code, payload = idempotency.run_once(db, who.user.id, idempotency_key, "POST",
                                             f"/admin/students/{student_id}/packages",
                                             body.model_dump(mode="json"), action)
    except idempotency.IdempotencyConflict as exc:
        raise HTTPException(409, "This Idempotency-Key was used for a different request.") from exc
    except Exception as exc:
        raise _errors(exc) from exc
    response.status_code = code
    return payload


@router.delete("/admin/grants/{grant_id}", status_code=204)
def admin_take_back(grant_id: UUID, who: Me, billing: Billing) -> Response:
    try:
        billing.take_back(who.user, grant_id)
    except Exception as exc:
        raise _errors(exc) from exc
    return Response(status_code=204)


@router.get("/admin/codes-used")
def admin_codes_used(who: Me, billing: Billing) -> dict[str, Any]:
    try:
        return {"codes_used": billing.codes_used(who.user)}
    except Exception as exc:
        raise _errors(exc) from exc
