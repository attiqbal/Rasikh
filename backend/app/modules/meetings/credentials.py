"""Provider credentials, by reference only (invariant 8).

A school's connection row stores `credential_ref`, a name such as `ZOOM_SCHOOL_7F3A`. The secret
itself (client id, client secret, tenant or account id) lives in the deployment's secret store and
reaches the process as environment variables `RASIKH_MEETINGS_<REF>_<FIELD>`. Nothing here logs,
returns or stores a secret value; errors name the missing field only.
"""

import os
import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Protocol

REF_RE = re.compile(r"^[A-Z][A-Z0-9_]{2,47}$")


class MissingCredential(LookupError):
    pass


@dataclass(frozen=True)
class Credential:
    """Resolved secret fields for one connection. `repr` hides the values."""

    ref: str
    fields: Mapping[str, str]

    def __repr__(self) -> str:
        return f"Credential(ref={self.ref!r}, fields=<{len(self.fields)} hidden>)"

    def get(self, name: str) -> str:
        try:
            return self.fields[name]
        except KeyError:
            raise MissingCredential(f"{self.ref}: field {name} is not set") from None


class CredentialSource(Protocol):
    def resolve(self, ref: str) -> Credential: ...


def valid_ref(ref: str) -> bool:
    return bool(REF_RE.match(ref))


class EnvCredentials:
    """Reads `RASIKH_MEETINGS_<REF>_<FIELD>` from the environment (filled from the secret store
    at deploy time)."""

    PREFIX = "RASIKH_MEETINGS_"

    def __init__(self, environ: Mapping[str, str] | None = None) -> None:
        self.environ = os.environ if environ is None else environ

    def resolve(self, ref: str) -> Credential:
        if not valid_ref(ref):
            raise MissingCredential("credential reference is not well formed")
        head = f"{self.PREFIX}{ref}_"
        fields = {k[len(head):].lower(): v for k, v in self.environ.items()
                  if k.startswith(head) and v}
        if not fields:
            raise MissingCredential(f"{ref}: no credential fields are set")
        return Credential(ref, fields)
