"""B0 files: the Doha-region store, its rules, and signed links."""

import uuid
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.config import Settings
from app.modules.contracts.files import FileError, FileNotFound, FileScope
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
    store = DbFileStore(session, LocalDisk(str(tmp_path), "", "k"))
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
    disk = LocalDisk(str(tmp_path), "", backends.DEV_SIGNING_KEY)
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


def test_s3_requests_are_sigv4_signed_and_links_expire() -> None:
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
    url = s3.signed_url("org/abc", uuid.uuid4(), 300, "واجب.pdf")
    assert "X-Amz-Expires=300" in url and "X-Amz-Signature=" in url
    assert url.startswith("https://storage.googleapis.com/rasikh-files/org/abc?")
