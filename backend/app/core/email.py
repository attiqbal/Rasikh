"""Email sending behind a small interface so the provider can change by configuration.

`ConsoleEmailSender` (development) logs only the recipient and subject, never the body, because
bodies carry one-time links (invariant 8); outside development it logs neither.
`PostmarkEmailSender` and `ResendEmailSender` call those providers' HTTP APIs.
"""

import logging
from dataclasses import dataclass, field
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
    reply_to: str | None = None  # replies go here instead of the no-reply sender


class EmailSender(Protocol):
    def send(self, message: EmailMessage) -> None: ...


class EmailDeliveryError(RuntimeError):
    pass


@dataclass
class ConsoleEmailSender:
    """No provider: the email is only noted in the log. The address and subject (which can hold
    a nickname) are shown in development only; on a server the log says just that an email was
    not sent, so no personal data reaches the logs (invariant 8)."""

    show_details: bool = True

    def send(self, message: EmailMessage) -> None:
        if self.show_details:
            log.info("email to=%s subject=%s (body not logged)", message.to, message.subject)
        else:
            log.info("email not sent: no email provider is set (stream=%s)", message.stream)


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
        if message.reply_to:
            payload["ReplyTo"] = message.reply_to
        try:
            resp = self._client.post(
                self.URL, json=payload, headers={"X-Postmark-Server-Token": self._token}
            )
        except httpx.HTTPError as exc:
            raise EmailDeliveryError("email provider unreachable") from exc
        if resp.status_code >= 300:
            raise EmailDeliveryError(f"email provider rejected message ({resp.status_code})")


class ResendEmailSender:
    URL = "https://api.resend.com/emails"

    def __init__(
        self, api_key: str, sender: str, client: httpx.Client | None = None
    ) -> None:
        self._key, self._sender = api_key, sender
        self._client = client or httpx.Client(timeout=10.0)

    def send(self, message: EmailMessage) -> None:
        payload: dict[str, object] = {
            "from": self._sender,
            "to": [message.to],
            "subject": message.subject,
            "text": message.text,
        }
        if message.html:
            payload["html"] = message.html
        if message.reply_to:
            payload["reply_to"] = message.reply_to
        try:
            resp = self._client.post(
                self.URL, json=payload, headers={"Authorization": f"Bearer {self._key}"}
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
    if s.email_provider == "resend":
        if not s.resend_api_key:
            raise RuntimeError("EXAMUTOR_RESEND_API_KEY is required for resend")
        return ResendEmailSender(s.resend_api_key, s.email_from)
    if s.email_provider == "console":
        return ConsoleEmailSender(show_details=s.env == "development")
    raise RuntimeError(f"unknown email provider {s.email_provider!r}")
