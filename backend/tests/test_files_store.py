"""B0 files: the Doha-region store, its rules, and signed links."""

import uuid
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.config import Settings
from app.modules.contracts.files import (
    INK_TYPE,
    LESSON_PACK_TYPE,
    FileError,
    FileNotFound,
    FileScope,
)
from app.modules.files import backends
from app.modules.files.backends import LocalDisk, ResidencyError, S3Compatible
from app.modules.files.service import DbFileStore, clean_filename
from app.modules.schools import models as schools


def _org(session: Session) -> uuid.UUID:
    nation = schools.Authority(level=1, kind="nation", name="N")
    session.add(nation)
    session.flush()
    org = schools.Organisation(name="S", nation_id=nation.id, curriculum_type="national",
                               controller_name="S LLC")
    session.add(org)
    session.flush()
    return org.id


def test_production_refuses_storage_outside_doha() -> None:
    with pytest.raises(ResidencyError):
        backends.build_backend(Settings(env="production", files_backend="local"))
    with pytest.raises(ResidencyError):
        backends.build_backend(Settings(env="production", files_backend="s3",
                                        files_region="eu-west-1", files_bucket="b",
                                        files_access_key="k", files_secret_key="s"))  # noqa: S106
    ok = backends.build_backend(Settings(env="production", files_backend="s3",
                                         files_region="me-central1", files_bucket="b",
                                         files_access_key="k", files_secret_key="s"))  # noqa: S106
    assert isinstance(ok, S3Compatible)


def test_store_rules(session: Session, tmp_path: Path) -> None:
    org = _org(session)
    store = DbFileStore(session, LocalDisk(str(tmp_path)))
    f = store.put(organisation_id=org, owner_id=None, filename="sheet.pdf",
                  content_type="application/pdf; charset=binary", data=b"%PDF-1",
                  scope=FileScope.CLASS, purpose="b2.resource", retention_days=30)
    assert f.content_type == "application/pdf" and f.delete_after is not None
    assert store.read(f.id, organisation_id=org) == b"%PDF-1"
    v2 = store.put(organisation_id=org, owner_id=None, filename="sheet.pdf",
                   content_type="application/pdf", data=b"%PDF-2", scope=FileScope.CLASS,
                   purpose="b2.resource", replaces=f.id)
    assert v2.version == 2 and v2.replaces == f.id
    for ctype in ("text/html", "image/svg+xml", "application/javascript"):
        with pytest.raises(FileError):
            store.put(organisation_id=org, owner_id=None, filename="x", content_type=ctype,
                      data=b"<x>", scope=FileScope.CLASS, purpose="b2.resource")
    for ctype in (INK_TYPE, LESSON_PACK_TYPE, "application/json"):  # what Rasikh itself saves
        assert store.put(organisation_id=org, owner_id=None, filename="x", content_type=ctype,
                         data=b"{}", scope=FileScope.CLASS,
                         purpose="b2.resource").content_type == ctype
    with pytest.raises(FileNotFound):
        store.get(f.id, organisation_id=uuid.uuid4())
    assert store.delete(f.id, organisation_id=uuid.uuid4(), actor_id=None) is False
    assert store.delete(f.id, organisation_id=org, actor_id=None) is True
    assert store.delete(f.id, organisation_id=org, actor_id=None) is False
    assert not (tmp_path / f"{org}/{f.id}").exists()


def test_clean_filename_keeps_arabic_and_drops_paths() -> None:
    assert clean_filename("..\\..\\etc/passwd") == "passwd"
    assert clean_filename("واجب‮.pdf") == "واجب.pdf"
    assert clean_filename("...") == "file"


def test_local_signed_link_downloads_once_signed_and_not_after_tampering(
        client: TestClient, session: Session, tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch) -> None:
    disk = LocalDisk(str(tmp_path))
    import app.modules.files.api as files_api
    monkeypatch.setattr(files_api, "backend", lambda: disk)
    org = _org(session)
    f = DbFileStore(session, disk).put(
        organisation_id=org, owner_id=None, filename="a.txt", content_type="text/plain",
        data=b"hello", scope=FileScope.CLASS, purpose="b2.resource")
    url = DbFileStore(session, disk).get_signed_url(f.id, organisation_id=org)
    r = client.get(url)
    assert r.status_code == 200 and r.content == b"hello"
    assert r.headers["content-disposition"].startswith("attachment")
    assert "sandbox" in r.headers["content-security-policy"]
    assert client.get(url.replace("sig=", "sig=0")).status_code == 404
    # Safari asks for sound and video a range at a time.
    part = client.get(url, headers={"Range": "bytes=1-2"})
    assert part.status_code == 206 and part.content == b"el"
    assert part.headers["content-range"] == "bytes 1-2/5"
    assert client.get(url, headers={"Range": "bytes=3-"}).content == b"lo"
    assert client.get(url, headers={"Range": "bytes=-2"}).content == b"lo"
    assert client.get(url, headers={"Range": "bytes=9-"}).status_code == 416


def test_links_never_point_at_the_bucket_and_production_has_its_own_key() -> None:
    prod = Settings(env="production", files_backend="s3", files_secret_key="bucket-secret")  # noqa: S106
    key = backends.link_key(prod)
    assert key not in (backends.DEV_SIGNING_KEY, "bucket-secret")
    link = backends.download_link(key, uuid.uuid4(), 300, "واجب.pdf")
    assert link.startswith("/api/v1/files/")
    with pytest.raises(RuntimeError):
        backends.link_key(Settings(env="production"))


def test_s3_requests_are_sigv4_signed() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, content=b"x")

    s3 = S3Compatible("https://storage.googleapis.com", "rasikh-files", "me-central1",
                      "GOOGKEY", "secret", client=httpx.Client(transport=httpx.MockTransport(
                          handler)))
    s3.write("org/abc", b"data", "image/png")
    auth = seen[0].headers["authorization"]
    assert auth.startswith("AWS4-HMAC-SHA256 Credential=GOOGKEY/")
    assert "/me-central1/s3/aws4_request" in auth and "authorization" not in auth.lower()[30:]


# ---- audit of 26 Dec 2026: a file must be what it says it is --------------------------------

HONEST = [
    ("application/pdf", b"%PDF-1.7\n"), ("image/png", b"\x89PNG\r\n\x1a\n"),
    ("image/jpeg", b"\xff\xd8\xff\xe0"), ("image/gif", b"GIF89a"),
    ("image/webp", b"RIFF\x24\x00\x00\x00WEBPVP8 "), ("image/heic", b"\x00\x00\x00\x18ftypheic"),
    ("application/zip", b"PK\x03\x04rest"), ("application/msword", b"\xd0\xcf\x11\xe0\xa1\xb1"),
    ("application/vnd.openxmlformats-officedocument.wordprocessingml.document", b"PK\x03\x04"),
    ("audio/webm", b"\x1a\x45\xdf\xa3voice"), ("audio/mpeg", b"ID3\x04"),
    ("video/mp4", b"\x00\x00\x00\x20ftypisom"), ("text/plain", b"<p>pupils write code</p>"),
    ("text/csv", b"name,class\n"), (INK_TYPE, b'{"strokes": []}'),
    (LESSON_PACK_TYPE, b"<!doctype html><title>pack</title>"),
]
DISGUISED = [
    ("image/png", b"<html><script>alert(1)</script></html>"),
    ("image/jpeg", b"MZ\x90\x00\x03"), ("application/pdf", b"PK\x03\x04"),
    ("image/gif", b"\x7fELF\x02\x01"), ("image/webp", b"RIFF\x24\x00\x00\x00WAVEfmt "),
    ("application/zip", b"%PDF-1.7"), ("image/heic", b"<svg onload=alert(1)>"),
    ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", b"MZ\x90\x00"),
    ("application/vnd.ms-excel", b"PK\x03\x04"),
    ("audio/webm", b"<!doctype html><script>"), ("audio/mpeg", b"MZ\x90\x00"),
    ("video/mp4", b"\n  <svg xmlns='http://www.w3.org/2000/svg'>"), ("video/webm", b"#!/bin/sh\n"),
    ("audio/wav", b"\x7fELF"),
]


def test_a_file_must_begin_like_the_kind_it_claims(session: Session, tmp_path: Path) -> None:
    org = _org(session)
    store = DbFileStore(session, LocalDisk(str(tmp_path)))
    for ctype, data in HONEST:
        f = store.put(organisation_id=org, owner_id=None, filename="f", content_type=ctype,
                      data=data, scope=FileScope.CLASS, purpose="b2.resource")
        assert f.content_type == ctype
    for ctype, data in DISGUISED:
        with pytest.raises(FileError, match="not the kind it says"):
            store.put(organisation_id=org, owner_id=None, filename="holiday.png",
                      content_type=ctype, data=data, scope=FileScope.CLASS,
                      purpose="b2.resource")
    # Nothing refused was written.
    assert len(list(tmp_path.rglob("*"))) == len(HONEST) + 1  # the files and the school's folder


def test_the_test_store_keeps_the_same_rule() -> None:
    from app.modules.contracts.testing import FakeFileStore
    fake = FakeFileStore()
    with pytest.raises(FileError):
        fake.put(organisation_id=uuid.uuid4(), owner_id=None, filename="x.png",
                 content_type="image/png", data=b"<html>", scope=FileScope.CLASS,
                 purpose="b2.resource")


class _Clamd:
    """A stand-in for the ClamAV daemon: reads INSTREAM chunks and answers as clamd does."""

    def __init__(self, reply: bytes) -> None:
        import socket
        import threading
        self.reply, self.seen = reply, b""
        self.sock = socket.socket()
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(1)
        self.port = self.sock.getsockname()[1]
        self.thread = threading.Thread(target=self._serve, daemon=True)
        self.thread.start()

    def _read(self, conn: object, n: int) -> bytes:
        out = b""
        while len(out) < n:
            got = conn.recv(n - len(out))  # type: ignore[attr-defined]
            if not got:
                break
            out += got
        return out

    def _serve(self) -> None:
        import struct
        conn, _ = self.sock.accept()
        with conn:
            assert self._read(conn, 10) == b"zINSTREAM\0"
            while True:
                (size,) = struct.unpack("!I", self._read(conn, 4))
                if size == 0:
                    break
                self.seen += self._read(conn, size)
            conn.sendall(self.reply)
        self.sock.close()


def test_virus_check_when_a_scanner_is_named(session: Session, tmp_path: Path) -> None:
    from app.modules.files.scan import ClamdScanner, build_scanner
    org = _org(session)
    big = b"%PDF-1.7 " + b"x" * 200_000  # more than one chunk

    def put(scan: ClamdScanner) -> None:
        DbFileStore(session, LocalDisk(str(tmp_path)), scan).put(
            organisation_id=org, owner_id=None, filename="w.pdf",
            content_type="application/pdf", data=big, scope=FileScope.CLASS,
            purpose="b2.resource")

    clean = _Clamd(b"stream: OK\0")
    put(ClamdScanner("127.0.0.1", clean.port))
    clean.thread.join(5)
    assert clean.seen == big, "every byte reaches the scanner"

    infected = _Clamd(b"stream: Win.Test.EICAR_HDB-1 FOUND\0")
    with pytest.raises(FileError, match="did not pass the virus check"):
        put(ClamdScanner("127.0.0.1", infected.port))

    # The scanner is switched on but silent, or answers something else: refuse, never wave through.
    with pytest.raises(FileError, match="could not be checked"):
        put(ClamdScanner("127.0.0.1", 1, timeout=1))
    loading = _Clamd(b"INSTREAM size limit exceeded. ERROR\0")
    with pytest.raises(FileError, match="could not be checked"):
        put(ClamdScanner("127.0.0.1", loading.port))
    assert len([p for p in tmp_path.rglob("*") if p.is_file()]) == 1, "only the clean file is kept"

    assert build_scanner(Settings()) is None, "off unless the server names a scanner"
    named = build_scanner(Settings(files_scan_clamd="clamav:3310"))
    assert isinstance(named, ClamdScanner) and (named.host, named.port) == ("clamav", 3310)
    assert build_scanner(Settings(files_scan_clamd="clamav")).port == 3310  # type: ignore[union-attr]
