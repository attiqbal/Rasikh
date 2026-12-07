"""What reports and exports carry about the settings they used, so a past report can always be
explained and a locally configured one is never mistaken for a comparable one."""

import hashlib
import json
from collections.abc import Iterable
from dataclasses import dataclass

from app.modules.policy.resolve import Resolved

LOCAL_STAMP = ("Locally configured: not comparable with other schools or earlier periods.")
LOCAL_STAMP_AR = "إعدادات محلية: غير قابلة للمقارنة مع مدارس أخرى أو فترات سابقة."


@dataclass(frozen=True)
class EffectiveSettings:
    values: dict[str, bool | int | str]
    locally_configured: tuple[str, ...]  # measurement settings changed below national level
    fingerprint: str  # stable hash of `values`; store it on every result and report

    @property
    def stamp(self) -> str | None:
        return LOCAL_STAMP if self.locally_configured else None


def effective(resolved: Iterable[Resolved]) -> EffectiveSettings:
    rs = sorted(resolved, key=lambda r: r.key)
    values = {r.key: r.value for r in rs}
    blob = json.dumps(values, sort_keys=True, separators=(",", ":")).encode()
    return EffectiveSettings(values, tuple(r.key for r in rs if r.locally_configured),
                             hashlib.sha256(blob).hexdigest()[:16])
