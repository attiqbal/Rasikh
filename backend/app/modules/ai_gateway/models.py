"""ai_gateway: record of tutor interactions (kept for the retention period, then deleted)."""

import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, created_at_col, uuid_pk


class TutorInteraction(Base):
    __tablename__ = "ai_gateway_interactions"
    __table_args__ = (
        CheckConstraint("mode in ('hint','explain','lesson')", name="mode"),
        CheckConstraint("outcome in ('served','fell_back','refused','capped')", name="outcome"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    # No foreign key: erasing a student deletes their rows explicitly, and logs outlive nothing.
    student_profile_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    question_version_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    context_ref: Mapped[str | None] = mapped_column(String(64))  # e.g. the lesson asked about
    mode: Mapped[str] = mapped_column(String(8))
    level: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    prompt_version: Mapped[str] = mapped_column(String(24))
    model: Mapped[str] = mapped_column(String(48))
    outcome: Mapped[str] = mapped_column(String(10))
    fallback_reason: Mapped[str | None] = mapped_column(String(48))
    tokens_in: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    tokens_out: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    student_message: Mapped[str | None] = mapped_column(Text)  # masked; deleted at expires_at
    reply: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
