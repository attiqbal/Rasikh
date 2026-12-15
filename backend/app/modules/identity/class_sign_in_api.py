"""HTTP API for picture and QR sign-in on a classroom device (B4 part 2).

Teacher (signed in, teaches the class or leads the school):
    GET    /api/v1/schools/classes/{class_id}/picture-sign-in           -> pupils, devices
    POST   /api/v1/schools/classes/{class_id}/picture-sign-in/device    -> sets the device cookie
    DELETE /api/v1/schools/classes/{class_id}/picture-sign-in/devices/{device_id}
    POST   /api/v1/schools/classes/{class_id}/picture-sign-in/cards     -> pictures (+QR) once
Classroom device (no session; the device cookie is the key):
    GET    /api/v1/auth/class-device                                     -> class and names
    POST   /api/v1/auth/class-device/pictures                            -> signed in as pupil
    POST   /api/v1/auth/class-device/qr                                  -> signed in as pupil
"""

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field

from app.api.deps import (
    Principal,
    check_origin,
    client_key,
    current_principal,
    get_identity,
    get_limiter,
    limit,
)
from app.config import Settings, get_settings
from app.core.ratelimit import RateLimiter
from app.modules.identity.class_sign_in import (
    DEVICE_COOKIE,
    DEVICE_TTL,
    PICTURES,
    SECRET_LENGTH,
    ClassSignIn,
    DeviceUnknown,
    PicturesLocked,
    WrongPictures,
)
from app.modules.identity.service import IdentityService
from app.modules.identity.sso_api import set_session_cookie
from app.modules.schools.service import Invalid, NotFound, Schools

router = APIRouter(prefix="/api/v1", tags=["identity-class-sign-in"],
                   dependencies=[Depends(check_origin)])
Config = Annotated[Settings, Depends(get_settings)]
Limiter = Annotated[RateLimiter, Depends(get_limiter)]
Me = Annotated[Principal, Depends(current_principal)]
DeviceToken = Annotated[str | None, Cookie(alias=DEVICE_COOKIE)]


def get_class_sign_in(identity: Annotated[IdentityService, Depends(get_identity)]
                      ) -> ClassSignIn:
    return ClassSignIn(identity.db, Schools(identity.db, identity))


Svc = Annotated[ClassSignIn, Depends(get_class_sign_in)]


def _do(fn: Any) -> Any:
    try:
        return fn()
    except NotFound as exc:
        raise HTTPException(404, "Not found") from exc
    except Invalid as exc:
        raise HTTPException(422, str(exc)) from exc


# ---- teacher ----------------------------------------------------------------------------------

@router.get("/schools/classes/{class_id}/picture-sign-in")
def overview(class_id: UUID, who: Me, svc: Svc) -> dict[str, Any]:
    actor = svc.schools.actor(who.user)
    pupils = _do(lambda: svc.overview(actor, class_id))
    devices = svc.devices(actor, class_id)
    return {"pupils": pupils, "pictures": list(PICTURES),
            "devices": [{"id": str(d.id), "label": d.label,
                         "expires_at": d.expires_at.isoformat(),
                         "last_used_at": d.last_used_at.isoformat() if d.last_used_at else None}
                        for d in devices]}


class DeviceIn(BaseModel):
    label: str = Field(default="", max_length=60)


@router.post("/schools/classes/{class_id}/picture-sign-in/device")
def set_up_device(class_id: UUID, body: DeviceIn, who: Me, svc: Svc, response: Response,
                  settings: Config) -> dict[str, Any]:
    """Make the browser this is called from the class's sign-in device. When the first pupil
    signs in on it, the pupil's session cookie replaces the teacher's."""
    actor = svc.schools.actor(who.user)
    token, dev = _do(lambda: svc.set_up_device(actor, class_id, body.label))
    response.set_cookie(DEVICE_COOKIE, token, httponly=True, secure=settings.cookie_secure,
                        samesite="strict", max_age=int(DEVICE_TTL.total_seconds()), path="/")
    return {"id": str(dev.id), "label": dev.label, "expires_at": dev.expires_at.isoformat()}


@router.delete("/schools/classes/{class_id}/picture-sign-in/devices/{device_id}",
               status_code=204)
def remove_device(class_id: UUID, device_id: UUID, who: Me, svc: Svc) -> None:
    actor = svc.schools.actor(who.user)
    _do(lambda: svc.remove_device(actor, class_id, device_id))


class CardsIn(BaseModel):
    # Empty: every pupil of the class without pictures yet. Listed: new pictures for these.
    pupil_ids: list[UUID] | None = Field(default=None, max_length=60)


@router.post("/schools/classes/{class_id}/picture-sign-in/cards")
def issue_cards(class_id: UUID, body: CardsIn, request: Request, who: Me, svc: Svc,
                limiter: Limiter) -> dict[str, Any]:
    limit(request, limiter, "picture-cards", str(who.user.id), 30, 3600)
    actor = svc.schools.actor(who.user)
    cards = _do(lambda: svc.issue(actor, class_id, body.pupil_ids))
    return {"cards": [{"pupil_id": str(c.pupil_id), "name": c.name, "pictures": c.pictures,
                       "qr": c.qr} for c in cards]}


# ---- classroom device ---------------------------------------------------------------------

@router.get("/auth/class-device")
def device_view(svc: Svc, device: DeviceToken = None) -> dict[str, Any]:
    try:
        return svc.device_view(device) | {"pictures": list(PICTURES)}
    except DeviceUnknown as exc:
        raise HTTPException(404, "This device is not set up for a class.") from exc


class PicturesIn(BaseModel):
    pupil_id: UUID
    pictures: list[int] = Field(min_length=SECRET_LENGTH, max_length=SECRET_LENGTH)


class QrIn(BaseModel):
    card: str = Field(min_length=10, max_length=200)


def _pupil_session(fn: Any, response: Response, settings: Settings,
                   identity: IdentityService) -> dict[str, Any]:
    try:
        user = fn()
    except DeviceUnknown as exc:
        raise HTTPException(404, "This device is not set up for a class.") from exc
    except PicturesLocked as exc:
        raise HTTPException(423, {"error": "locked",
                                  "message": "Ask your teacher for new pictures."}) from exc
    except WrongPictures as exc:
        raise HTTPException(401, {"error": "wrong", "message": "Try again."}) from exc
    return set_session_cookie(response, settings, identity.start_session(user))


@router.post("/auth/class-device/pictures")
def sign_in_pictures(body: PicturesIn, request: Request, response: Response, svc: Svc,
                     limiter: Limiter, settings: Config,
                     identity: Annotated[IdentityService, Depends(get_identity)],
                     device: DeviceToken = None) -> dict[str, Any]:
    limit(request, limiter, "class-device-ip", client_key(request), 120, 900)
    return _pupil_session(lambda: svc.sign_in_pictures(device, body.pupil_id, body.pictures),
                          response, settings, identity)


@router.post("/auth/class-device/qr")
def sign_in_qr(body: QrIn, request: Request, response: Response, svc: Svc, limiter: Limiter,
               settings: Config, identity: Annotated[IdentityService, Depends(get_identity)],
               device: DeviceToken = None) -> dict[str, Any]:
    limit(request, limiter, "class-device-ip", client_key(request), 120, 900)
    return _pupil_session(lambda: svc.sign_in_qr(device, body.card), response, settings,
                          identity)
