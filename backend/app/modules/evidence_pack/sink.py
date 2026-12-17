"""B7's implementation of `contracts.evidence.SINK`: events from every stream are kept in
`evidence_profile_events` for the learner profile and the school evidence pack.

Idempotent: an event with an origin is stored once per (origin, pupil, standard); handing it on
again replaces the score and time. Events without an organisation take the pupil's school.
"""

from collections.abc import Iterable, Sequence
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.modules.contracts.evidence import SINK, EvidenceEvent, EvidenceSource
from app.modules.evidence_pack.models import ProfileEvent
from app.modules.schools import models as schools_models
from app.modules.tenancy.query import scoped


class ProfileEvidenceSink:
    def record(self, db: Session, events: Sequence[EvidenceEvent]) -> None:
        for e in events:
            org = e.organisation_id
            if org is None:
                p = db.get(schools_models.Pupil, e.pupil_id)
                if p is None:
                    raise ValueError("evidence for an unknown pupil")
                org = p.organisation_id
            row = None
            if e.origin_id is not None:
                row = db.scalar(select(ProfileEvent).where(
                    ProfileEvent.origin_kind == e.origin_kind,
                    ProfileEvent.origin_id == e.origin_id,
                    ProfileEvent.pupil_id == e.pupil_id,
                    ProfileEvent.standard_code == e.standard_code))
            if row is None:
                db.add(ProfileEvent(organisation_id=org, pupil_id=e.pupil_id,
                                    standard_code=e.standard_code, framework_id=e.framework_id,
                                    source=e.source.value, score=e.score, at=e.at,
                                    origin_kind=e.origin_kind, origin_id=e.origin_id,
                                    method=e.method))
            else:
                row.source, row.score, row.at, row.method = e.source.value, e.score, e.at, e.method
        db.flush()


def retract(db: Session, origin_kind: str, origin_ids: Iterable[UUID]) -> int:
    """Remove events whose origin was corrected or withdrawn (B7's own; other streams would
    need a retract call in B0's contract, an open item)."""
    ids = list(origin_ids)
    if not ids:
        return 0
    res = db.execute(delete(ProfileEvent).where(ProfileEvent.origin_kind == origin_kind,
                                                ProfileEvent.origin_id.in_(ids)))
    db.flush()
    return int(res.rowcount or 0)  # type: ignore[attr-defined]


def events_for(db: Session, organisation_id: UUID,
               pupil_ids: Iterable[UUID]) -> list[EvidenceEvent]:
    """Every stored event for these pupils in this school, oldest first: the continuous
    assessment record other modules read (the learner pathway). Practice events are included
    and keep their source, so readers must filter with `is_reported_evidence` for anything
    reported."""
    ids = list(set(pupil_ids))
    if not ids:
        return []
    rows = db.scalars(scoped(select(ProfileEvent).where(ProfileEvent.pupil_id.in_(ids)),
                             ProfileEvent.organisation_id, {organisation_id})
                      .order_by(ProfileEvent.at, ProfileEvent.id))
    return [EvidenceEvent(pupil_id=r.pupil_id, standard_code=r.standard_code,
                          source=EvidenceSource(r.source), score=r.score, at=r.at,
                          framework_id=r.framework_id, organisation_id=r.organisation_id,
                          origin_kind=r.origin_kind, origin_id=r.origin_id, method=r.method)
            for r in rows]


SINK.bind(ProfileEvidenceSink())
