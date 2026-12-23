"""Database foundation: declarative base, naming convention, engine and session helpers.

Each module defines its own tables in `app/modules/<module>/models.py` and prefixes table names
with the module name. Modules reference other modules' tables only by foreign-key string, never
by importing their models (see docs/architecture/DATA_MODEL.md).
"""

import uuid
from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import DateTime, MetaData, Uuid, create_engine, func, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from app.config import get_settings

NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


def uuid_pk() -> Mapped[uuid.UUID]:
    return mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()")
    )


def created_at_col() -> Mapped[object]:
    """Server-assigned creation time (timestamptz). The database clock, never the client's."""
    return mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


def one_at_a_time(db: Session, key: str) -> None:
    """Wait for any other request doing the same thing (a double click, two tabs, two teachers),
    then go on. The second then finds the first one's rows and returns them (invariant 6). The
    lock is held to the end of the transaction."""
    db.execute(text("select pg_advisory_xact_lock(hashtextextended(:k, 0))"), {"k": key})


def make_engine(url: str | None = None) -> Engine:
    settings = get_settings()
    return create_engine(url or settings.database_url, pool_pre_ping=True,
                         pool_size=settings.db_pool_size, max_overflow=settings.db_max_overflow)


@contextmanager
def session_scope(engine: Engine) -> Iterator[Session]:
    """One transaction: commit on success, roll back on error."""
    factory = sessionmaker(engine, expire_on_commit=False)
    with factory() as session:
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
