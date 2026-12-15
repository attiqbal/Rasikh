"""Where early-warning signals come from, as an interface. The module never reads other
modules' tables.

`SignalSource.signals(class_id, now)` gives each pupil's learning signals: tasks due and missed
in the last 14 days (B3 assignments), bands on the last supervised check-ins (WS4 learning
loop) and practice days (WS4). The adapter over B3 and WS4 is added when B3 merges; until then
`NoSignals` gives nothing, so no flag is raised.
"""

from collections.abc import Sequence
from datetime import datetime
from typing import Protocol
from uuid import UUID

from app.modules.early_warning.rules import PupilSignals
from app.modules.policy.store import ScopeChain
from app.modules.schools.service import SchoolClass
from app.modules.tenancy.memberships import Membership


class Directory(Protocol):
    """WS3's schools directory (`learner_intelligence.ports.SchoolsProfileDirectory`)."""

    def memberships_for(self, person_id: UUID) -> Sequence[Membership]: ...
    def school_class(self, class_id: UUID) -> SchoolClass | None: ...
    def scope_chain(self, class_id: UUID) -> ScopeChain: ...
    def pupils_in(self, class_id: UUID) -> Sequence[UUID]: ...


class SignalSource(Protocol):
    def signals(self, class_id: UUID, now: datetime) -> Sequence[PupilSignals]: ...


class NoSignals:
    def signals(self, class_id: UUID, now: datetime) -> Sequence[PupilSignals]:
        return []
