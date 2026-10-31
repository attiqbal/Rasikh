"""HTTP API of the trap library: browse traps and read one trap page. Signed-in users only."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import Principal, check_origin, current_principal
from app.config import Settings, get_settings
from app.modules.learn import traps

router = APIRouter(prefix="/api/v1", tags=["traps"], dependencies=[Depends(check_origin)])
Me = Annotated[Principal, Depends(current_principal)]
Cfg = Annotated[Settings, Depends(get_settings)]


@router.get("/traps")
def list_traps(who: Me, settings: Cfg) -> dict[str, Any]:
    return {"traps": [traps.summary(t) for t in traps.visible(settings)]}


@router.get("/traps/{code}")
def get_trap(code: str, who: Me, settings: Cfg) -> dict[str, Any]:
    trap = traps.find(settings, code)
    if trap is None:
        raise HTTPException(404, "Not found")
    return traps.page(trap)
