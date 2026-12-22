"""The AI lab's own log: every prompt-studio run, by a pupil (Grade 8 and up, with B9's
`ai_subject_genai` permission) or by class staff on the class screen. Kept for the AI log
period, then deleted; the teacher can read their class's runs."""

import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, uuid_pk
from app.modules.contracts.privacy import Classification, classify, register_personal_data

OUTCOMES = ("served", "refused_by_model", "rejected", "failed", "refused", "capped",
            "safety", "fell_back")


class PromptRun(Base):
    __tablename__ = "ai_lab_prompt_runs"
    __table_args__ = (
        UniqueConstraint("asked_by", "client_key", name="uq_ai_lab_prompt_runs_client_key"),
        CheckConstraint("outcome in (" + ",".join(f"'{o}'" for o in OUTCOMES) + ")",
                        name="outcome"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("schools_organisations.id"), index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    pupil_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("schools_pupils.id"),
                                                       index=True)
    asked_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("identity_users.id"),
                                                index=True)
    client_key: Mapped[str] = mapped_column(String(64))
    challenge: Mapped[str] = mapped_column(String(24))
    language: Mapped[str] = mapped_column(String(2))
    prompt: Mapped[str | None] = mapped_column(Text)  # masked; None when nothing was sent
    checks: Mapped[dict[str, bool]] = mapped_column(JSONB)
    reply: Mapped[str | None] = mapped_column(Text)
    outcome: Mapped[str] = mapped_column(String(16))
    reason: Mapped[str | None] = mapped_column(String(48))
    prompt_version: Mapped[str] = mapped_column(String(24))
    checks_version: Mapped[str] = mapped_column(String(24))
    screen_version: Mapped[str | None] = mapped_column(String(16))
    model: Mapped[str] = mapped_column(String(48))
    tokens_in: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    tokens_out: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


register_personal_data("ai_lab_prompt_runs", "pupil_id")
classify("ai_lab_prompt_runs", Classification.C3,
         "ai.pupil_log_days (180 by default), then deleted")
