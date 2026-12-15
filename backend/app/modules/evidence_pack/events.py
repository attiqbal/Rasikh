"""The evidence event B7 publishes, matching B0's `contracts.evidence.EvidenceEvent`
(docs/architecture/BUILD_2031.md, "Shared contracts"):

    EvidenceEvent(pupil_id, standard_code, source: practice|teacher|supervised|oral|project,
                  score, at)

Coded against the signature before B0 merged (merge plan rule 1). When B0 lands on
`rasikh-2031`, this file becomes a re-export of `app.modules.contracts.evidence` and nothing
else in B7 changes.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from uuid import UUID

SourceName = Literal["practice", "teacher", "supervised", "oral", "project"]


@dataclass(frozen=True)
class EvidenceEvent:
    pupil_id: UUID
    standard_code: str
    source: SourceName
    score: float
    at: datetime
