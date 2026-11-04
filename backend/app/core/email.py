"""Email sending behind a small interface so the provider can change by configuration.

`ConsoleEmailSender` (development) logs only the recipient and subject, never the body, because
bodies carry one-time links (invariant 8). `OutboxEmailSender` (development only) appends whole
messages to a local file so a private test box can follow sign-up links without a real email
provider; the file is not a log and never leaves the machine. `PostmarkEmailSender` calls
Postmark's HTTP API.
"""

import logging
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol

import httpx

from app.config import Settings, get_settings

log = logging.getLogger("examutor.email")


@dataclass(frozen=True)
class EmailMessage:
    to: str
    subject: str
    text: str
    html: str | None = None
    stream: str = "outbound"  # transactional stream name at the provider


class EmailSender(Protocol):
    def send(self, message: EmailMessage) -> None: ...


class EmailDeliveryError(RuntimeError):
    pass


class ConsoleEmailSender:
    def send(self, message: EmailMessage) -> None:
        log.info("email to=%s subject=%s (body not logged)", message.to, message.subject)


@dataclass(frozen=True)
class OutboxEmailSender:
    """Development only: append each message, links included, to a local outbox file."""

    path: Path

    def send(self, message: EmailMessage) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S UTC")
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(f"\n===== Email (not sent, dev outbox) {stamp} =====\n"
                     f"To: {message.to}\nSubject: {message.subject}\n\n{message.text}\n"
                     "===== end of email =====\n")
        log.info("email to=%s subject=%s written to the dev outbox", message.to, message.subject)


@dataclass
class FakeEmailSender:
    """Collects messages for tests."""

    sent: list[EmailMessage] = field(default_factory=list)

    def send(self, message: EmailMessage) -> None:
        self.sent.append(message)


class PostmarkEmailSender:
    URL = "https://api.postmarkapp.com/email"

    def __init__(
        self, token: str, sender: str, client: httpx.Client | None = None
    ) -> None:
        self._token, self._sender = token, sender
        self._client = client or httpx.Client(timeout=10.0)

    def send(self, message: EmailMessage) -> None:
        payload = {
            "From": self._sender,
            "To": message.to,
            "Subject": message.subject,
            "TextBody": message.text,
            "MessageStream": message.stream,
        }
        if message.html:
            payload["HtmlBody"] = message.html
        try:
            resp = self._client.post(
                self.URL, json=payload, headers={"X-Postmark-Server-Token": self._token}
            )
        except httpx.HTTPError as exc:
            raise EmailDeliveryError("email provider unreachable") from exc
        if resp.status_code >= 300:
            raise EmailDeliveryError(f"email provider rejected message ({resp.status_code})")


def build_email_sender(settings: Settings | None = None) -> EmailSender:
    s = settings or get_settings()
    if s.email_provider == "postmark":
        if not s.postmark_server_token:
            raise RuntimeError("EXAMUTOR_POSTMARK_SERVER_TOKEN is required for postmark")
        return PostmarkEmailSender(s.postmark_server_token, s.email_from)
    if s.email_provider == "console":
        return ConsoleEmailSender()
    if s.email_provider == "outbox":
        if s.env != "development":
            raise RuntimeError("the outbox email provider is for development only")
        return OutboxEmailSender(Path(s.dev_outbox_file))
    raise RuntimeError(f"unknown email provider {s.email_provider!r}")
