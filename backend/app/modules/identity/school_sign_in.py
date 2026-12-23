"""A pupil's sign-in belongs to the school: it is issued and reset there, holds no email address,
and the school's records hang from it. So a pupil cannot change it, add to it or close it."""

from uuid import UUID

from fastapi import Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import Principal, current_principal, get_db
from app.modules.schools.models import Pupil


def is_school_pupil(db: Session, user_id: UUID) -> bool:
    return db.scalar(select(Pupil.id).where(Pupil.user_id == user_id).limit(1)) is not None


def own_sign_in(who: Principal = Depends(current_principal),
                db: Session = Depends(get_db)) -> None:
    if is_school_pupil(db, who.user.id):
        raise HTTPException(403, "Your school looks after your sign-in. Ask your teacher.")
