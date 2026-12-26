"""Virus check for uploads. Off unless the server names a scanner.

Set `EXAMUTOR_FILES_SCAN_CLAMD=host:port` to send every upload to a ClamAV daemon on the
server's own private network (deploy/compose.yml has one behind the `scan` profile). The bytes
never leave the server: clamd answers "OK" or the name of what it found, and nothing about the
file is logged but that it was refused.

When a scanner is named and does not answer, the upload is refused and the person is asked to
try again: a school that turned checking on must not have files slip through unchecked.
"""

import logging
import socket
import struct
from dataclasses import dataclass
from typing import Protocol

from app.config import Settings
from app.modules.contracts.files import FileError

log = logging.getLogger(__name__)
FOUND = "this file did not pass the virus check"
NOT_CHECKED = "the file could not be checked for viruses just now; try again in a minute"
_CHUNK = 64 * 1024


class Scanner(Protocol):
    def check(self, data: bytes) -> None:
        """Returns for a clean file; raises `FileError` for an infected or unchecked one."""
        ...


@dataclass(frozen=True)
class ClamdScanner:
    """Speaks clamd's INSTREAM command: length-prefixed chunks, then a zero length."""

    host: str
    port: int = 3310
    timeout: float = 20.0

    def check(self, data: bytes) -> None:
        try:
            with socket.create_connection((self.host, self.port), timeout=self.timeout) as s:
                s.sendall(b"zINSTREAM\0")
                for i in range(0, len(data), _CHUNK):
                    part = data[i:i + _CHUNK]
                    s.sendall(struct.pack("!I", len(part)) + part)
                s.sendall(struct.pack("!I", 0))
                reply = b""
                while not reply.endswith(b"\0") and len(reply) < 4096:
                    got = s.recv(1024)
                    if not got:
                        break
                    reply += got
        except OSError as exc:
            log.warning("virus check: the scanner did not answer")
            raise FileError(NOT_CHECKED) from exc
        answer = reply.rstrip(b"\0\n").decode("utf-8", "replace")
        if answer.endswith("FOUND"):
            log.warning("virus check: an upload was refused")
            raise FileError(FOUND)
        if not answer.endswith("OK"):
            # A size limit, a scanner still loading its signatures, a reply we do not know.
            log.warning("virus check: the scanner could not check an upload")
            raise FileError(NOT_CHECKED)


def build_scanner(settings: Settings) -> Scanner | None:
    where = settings.files_scan_clamd.strip()
    if not where:
        return None
    host, _, port = where.rpartition(":")
    if not host:
        host, port = where, "3310"
    return ClamdScanner(host, int(port))
