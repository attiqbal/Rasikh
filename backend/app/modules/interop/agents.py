"""A scoped, logged API for AI agents a school approved (method `agent-api-v1`).

An agent (a teacher's AI assistant, a planning tool) gets a bearer token for one school with a
short list of scopes and an expiry. Every call, allowed or refused, is logged with the route
template and status only.

Rules (each has a test):
- No scope reaches pupils' or parents' personal data: not names, answers, results, messages or
  welfare notes. A scope that would is refused at registration; it is not a setting.
- The authority must permit agents (`interop.agent_api_permitted`) and the school switch them
  on (`interop.agent_api_enabled`); turning either off stops every token at once.
- Tokens are shown once, stored only as a hash, expire (`interop.agent_token_days`), and can be
  revoked by a school admin. Agents only read; they cannot change anything in v1.
- Answer keys are never sent to an agent.
"""

import secrets
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.identity import security
from app.modules.interop.access import Access, NotFound, Refused
from app.modules.interop.models import AgentCall, AgentClient
from app.modules.schools.access import Actor

METHOD_VERSION = "agent-api-v1"
PREFIX = "rsk_"
# Non-personal, read-only scopes. Adding one needs a review against the rule above.
SCOPES: dict[str, str] = {
    "standards:read": "Read the standards frameworks and their CASE export.",
    "classes:read": "Read the school's class names, grades and pupil counts (no names).",
    "items:read": "Read the school's accepted imported items, without answer keys.",
}
PERSONAL_WORDS = ("pupil", "student", "parent", "message", "welfare", "safeguard", "answer",
                  "result", "mark", "grade_book", "gradebook", "attendance", "portfolio")
OFF = "AI agents are not switched on for this school."


class AgentDenied(PermissionError):
    """401/403 for an agent call; `status` is the HTTP status to answer and log."""

    def __init__(self, status: int) -> None:
        super().__init__(status)
        self.status = status


def _now() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True)
class IssuedAgent:
    client: AgentClient
    token: str  # shown once


@dataclass
class AgentService:
    db: Session
    access: Access
    now: Callable[[], datetime] = _now

    def _check_scopes(self, scopes: list[str]) -> list[str]:
        wanted = list(dict.fromkeys(s.strip() for s in scopes if s.strip()))
        if not wanted:
            raise Refused("Choose at least one scope")
        for s in wanted:
            if s not in SCOPES:
                if any(w in s.lower() for w in PERSONAL_WORDS):
                    raise Refused(f"{s}: agents never get pupils' or parents' personal data")
                raise Refused(f"{s}: unknown scope")
        return wanted

    def register(self, actor: Actor, org_id: UUID, *, name: str, purpose: str,
                 scopes: list[str]) -> IssuedAgent:
        self.access.require_admin(actor, org_id)
        self.access.require_on(org_id, "interop.agent_api_enabled", OFF)
        wanted = self._check_scopes(scopes)
        if not name.strip() or not purpose.strip():
            raise Refused("Give the agent a name and say what it is for")
        days = self.access.setting(org_id, "interop.agent_token_days")
        assert isinstance(days, int)  # noqa: S101 - registry type
        prefix = secrets.token_hex(4)
        secret = secrets.token_urlsafe(32)
        token = f"{PREFIX}{prefix}_{secret}"
        row = AgentClient(organisation_id=org_id, name=name.strip()[:80],
                          purpose=purpose.strip()[:300], scopes=wanted, token_prefix=prefix,
                          token_hash=security.token_hash(token), created_by=actor.person_id,
                          expires_at=self.now() + timedelta(days=days))
        self.db.add(row)
        self.db.flush()
        return IssuedAgent(row, token)

    def clients(self, actor: Actor, org_id: UUID) -> list[AgentClient]:
        self.access.require_admin(actor, org_id)
        return list(self.db.scalars(select(AgentClient).where(
            AgentClient.organisation_id == org_id).order_by(AgentClient.created_at)))

    def revoke(self, actor: Actor, client_id: UUID) -> AgentClient:
        row = self.db.get(AgentClient, client_id)
        if row is None:
            raise NotFound
        self.access.require_admin(actor, row.organisation_id)
        if row.revoked_at is None:
            row.revoked_at, row.revoked_by = self.now(), actor.person_id
            self.db.flush()
        return row

    def calls(self, actor: Actor, client_id: UUID, limit: int = 200) -> list[AgentCall]:
        row = self.db.get(AgentClient, client_id)
        if row is None:
            raise NotFound
        self.access.require_admin(actor, row.organisation_id)
        return list(self.db.scalars(select(AgentCall).where(AgentCall.client_id == client_id)
                                    .order_by(AgentCall.id.desc()).limit(limit)))

    # ---- each call -----------------------------------------------------------------------

    def log(self, client: AgentClient | None, scope: str, route: str, status: int) -> None:
        self.db.add(AgentCall(client_id=client.id if client else None,
                              organisation_id=client.organisation_id if client else None,
                              scope=scope[:40], route=route[:120], status_code=status))
        self.db.flush()

    def authenticate(self, authorization: str | None, scope: str, route: str) -> AgentClient:
        """The calling agent, if its token is live and carries `scope`; logs every outcome."""
        client = None
        try:
            token = (authorization or "").removeprefix("Bearer ").strip()
            if not token.startswith(PREFIX) or "_" not in token[len(PREFIX):]:
                raise AgentDenied(401)
            prefix = token[len(PREFIX):].split("_", 1)[0]
            client = self.db.scalar(select(AgentClient).where(AgentClient.token_prefix == prefix))
            if client is None or not secrets.compare_digest(client.token_hash,
                                                            security.token_hash(token)):
                client = None
                raise AgentDenied(401)
            if client.revoked_at is not None or client.expires_at <= self.now():
                raise AgentDenied(401)
            if self.access.setting(client.organisation_id, "interop.agent_api_enabled") \
                    is not True:
                raise AgentDenied(403)
            if scope not in client.scopes:
                raise AgentDenied(403)
        except AgentDenied as exc:
            self.log(client, scope, route, exc.status)
            raise
        self.log(client, scope, route, 200)
        return client
