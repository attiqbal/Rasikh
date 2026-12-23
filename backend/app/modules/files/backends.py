"""Where file bytes live.

- LocalDisk: a folder (development and tests).
- S3Compatible: any S3-compatible bucket, signed with AWS Signature V4 (standard library only).
  Production uses a bucket in Google Cloud's Doha region (me-central1) through the XML API with
  HMAC keys.

Download links for both point at our own `/api/v1/files/{id}/download` and carry an HMAC
signature and an expiry. The bucket itself is never opened to browsers: the site's security
policy allows media and data only from its own address, so a bucket link could not play a voice
note, show a photo or read a page of handwriting.

Neither backend logs keys, URLs or file names (invariant 8).
"""

import hashlib
import hmac
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol
from urllib.parse import quote, urlencode, urlsplit

import httpx

from app.config import Settings


class BlobBackend(Protocol):
    def write(self, key: str, data: bytes, content_type: str) -> None: ...

    def read(self, key: str) -> bytes: ...

    def remove(self, key: str) -> None:
        """Idempotent: removing a missing key is not an error."""
        ...


class ResidencyError(RuntimeError):
    """The configured bucket is outside the allowed (Doha) regions."""


def _safe_key(key: str) -> str:
    parts = key.split("/")
    if not parts or any(p in ("", ".", "..") for p in parts):
        raise ValueError("bad storage key")
    return key


def sign_download(secret: str, file_id: uuid.UUID, expires: int, name: str | None) -> str:
    msg = f"{file_id}:{expires}:{name or ''}".encode()
    return hmac.new(secret.encode(), msg, hashlib.sha256).hexdigest()


def download_link(secret: str, file_id: uuid.UUID, expires_in: int, name: str | None) -> str:
    expires = int(time.time()) + expires_in
    query = {"exp": str(expires), "sig": sign_download(secret, file_id, expires, name)}
    if name:
        query["name"] = name
    return f"/api/v1/files/{file_id}/download?{urlencode(query)}"


class LocalDisk:
    def __init__(self, root: str) -> None:
        self.root = Path(root)

    def _path(self, key: str) -> Path:
        return self.root / _safe_key(key)

    def write(self, key: str, data: bytes, content_type: str) -> None:
        path = self._path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".part")
        tmp.write_bytes(data)
        tmp.replace(path)

    def read(self, key: str) -> bytes:
        return self._path(key).read_bytes()

    def remove(self, key: str) -> None:
        self._path(key).unlink(missing_ok=True)


class S3Compatible:
    """Minimal SigV4 client: PUT, GET and DELETE. Path-style addressing."""

    def __init__(self, endpoint: str, bucket: str, region: str, access_key: str,
                 secret_key: str, client: httpx.Client | None = None) -> None:
        self.endpoint = endpoint.rstrip("/")
        self.host = urlsplit(self.endpoint).netloc
        self.bucket = bucket
        self.region = region
        self.access_key = access_key
        self.secret_key = secret_key
        self.client = client or httpx.Client(timeout=30.0)

    def _path(self, key: str) -> str:
        return f"/{self.bucket}/{quote(_safe_key(key), safe='/')}"

    def _signing_key(self, day: str) -> bytes:
        k = ("AWS4" + self.secret_key).encode()
        for part in (day, self.region, "s3", "aws4_request"):
            k = hmac.new(k, part.encode(), hashlib.sha256).digest()
        return k

    def _sign(self, method: str, path: str, query: dict[str, str], headers: dict[str, str],
              payload_hash: str, now: datetime) -> str:
        day = now.strftime("%Y%m%d")
        signed = ";".join(sorted(h.lower() for h in headers))
        canonical = "\n".join([
            method, path,
            "&".join(f"{quote(k, safe='-_.~')}={quote(v, safe='-_.~')}"
                     for k, v in sorted(query.items())),
            "".join(f"{h.lower()}:{headers[h].strip()}\n" for h in sorted(headers,
                                                                          key=str.lower)),
            signed, payload_hash])
        scope = f"{day}/{self.region}/s3/aws4_request"
        to_sign = "\n".join(["AWS4-HMAC-SHA256", now.strftime("%Y%m%dT%H%M%SZ"), scope,
                             hashlib.sha256(canonical.encode()).hexdigest()])
        return hmac.new(self._signing_key(day), to_sign.encode(), hashlib.sha256).hexdigest()

    def _request(self, method: str, key: str, data: bytes = b"",
                 extra: dict[str, str] | None = None) -> httpx.Response:
        now = datetime.now(UTC)
        path = self._path(key)
        payload_hash = hashlib.sha256(data).hexdigest()
        headers = {"host": self.host, "x-amz-content-sha256": payload_hash,
                   "x-amz-date": now.strftime("%Y%m%dT%H%M%SZ"), **(extra or {})}
        sig = self._sign(method, path, {}, headers, payload_hash, now)
        scope = f"{now.strftime('%Y%m%d')}/{self.region}/s3/aws4_request"
        signed = ";".join(sorted(h.lower() for h in headers))
        headers["authorization"] = (
            f"AWS4-HMAC-SHA256 Credential={self.access_key}/{scope}, "
            f"SignedHeaders={signed}, Signature={sig}")
        return self.client.request(method, self.endpoint + path, content=data or None,
                                   headers=headers)

    def write(self, key: str, data: bytes, content_type: str) -> None:
        r = self._request("PUT", key, data, {"content-type": content_type})
        if r.status_code >= 300:
            raise RuntimeError(f"file store write failed ({r.status_code})")

    def read(self, key: str) -> bytes:
        r = self._request("GET", key)
        if r.status_code >= 300:
            raise RuntimeError(f"file store read failed ({r.status_code})")
        return r.content

    def remove(self, key: str) -> None:
        r = self._request("DELETE", key)
        if r.status_code >= 300 and r.status_code != 404:
            raise RuntimeError(f"file store delete failed ({r.status_code})")


DEV_SIGNING_KEY = "development-only-file-link-key"  # noqa: S105 - refused outside development


def link_key(settings: Settings) -> str:
    """The key that signs download links: its own setting, else one derived from the bucket's
    secret (which only the server holds), else the development key."""
    if settings.files_url_signing_key:
        return settings.files_url_signing_key
    if settings.files_secret_key:
        return hmac.new(settings.files_secret_key.encode(), b"rasikh-file-links",
                        hashlib.sha256).hexdigest()
    if settings.env not in ("development", "test"):
        raise RuntimeError("file links need a signing key")
    return DEV_SIGNING_KEY


def build_backend(settings: Settings) -> BlobBackend:
    dev = settings.env in ("development", "test")
    if settings.files_backend == "s3":
        if not dev and settings.files_region not in settings.files_allowed_regions:
            raise ResidencyError("the file bucket must be in an allowed (Doha) region")
        if not (settings.files_bucket and settings.files_access_key
                and settings.files_secret_key):
            raise RuntimeError("files_backend=s3 needs a bucket and HMAC keys")
        return S3Compatible(settings.files_endpoint, settings.files_bucket,
                            settings.files_region, settings.files_access_key,
                            settings.files_secret_key)
    if settings.files_backend != "local":
        raise RuntimeError("files_backend must be 'local' or 's3'")
    if not dev:
        raise ResidencyError("local file storage is for development only")
    return LocalDisk(settings.files_local_dir)
