"""Setting definitions and the registry each module adds its settings to."""

import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from enum import StrEnum

from app.modules.tenancy.scopes import Level

Value = bool | int | str


class SettingClass(StrEnum):
    # Display and privacy: freely configurable within the levels and range allowed.
    DISPLAY = "display"
    # Measurement (bands, cut-offs, method version, periods, comparison rules): values come only
    # from approved measurement profiles (the `choices`), and any change below national level
    # stamps exports "locally configured" (red-team C2).
    MEASUREMENT = "measurement"


class Effect(StrEnum):
    IMMEDIATE = "immediate"
    # Anything that changes how results compare takes effect from the next assessment period,
    # so one period is never judged by two rules.
    NEXT_PERIOD = "next_period"


# Things that are never settings (ADR 0003). A key that looks like one is refused at registration.
NEVER: dict[str, str] = {
    "leaderboard": "no leaderboards or public ranking of pupils",
    "public_rank": "no leaderboards or public ranking of pupils",
    "pupil_ranking": "no leaderboards or public ranking of pupils",
    "deterministic_scoring": "scoring is always deterministic server code (invariant 1)",
    "server_clock": "server time is the only clock (invariant 5)",
    "ownership_check": "authorisation by ownership is always on (invariant 7)",
    "log_personal_data": "no personal data in logs or prompts (invariant 8)",
    "placeholder_guard": "placeholder data is never shown as official",
    "practice_as_evidence": "practice signals are never reported evidence (red-team C1)",
    "wellbeing_export": "wellbeing answers never leave the school",
    "legal_privacy": "legal privacy duties are not optional",
    "certificate_prediction": "Rasikh never predicts a pupil's certificate percentage (WS6)",
}

KEY_RE = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$")


class RegistryError(ValueError):
    pass


@dataclass(frozen=True)
class SettingDef:
    key: str  # "<module>.<name>", e.g. "wellbeing.quiet_hours_start"
    type: type[bool] | type[int] | type[str]
    default: Value
    setting_class: SettingClass
    levels: frozenset[Level]  # levels that may set a value (PLATFORM is the code default)
    owner: str  # the workstream or module that owns it, e.g. "WS0"
    description: str
    lockable: bool = True  # whether a higher level may lock it for those below
    minimum: int | None = None  # for int settings
    maximum: int | None = None
    # Allowed values; for measurement settings, the approved measurement profiles.
    choices: tuple[Value, ...] | None = None
    effect: Effect = Effect.IMMEDIATE
    # Another boolean setting that must resolve True before this one can be True
    # (e.g. a school may switch the wellbeing check-in on only once its authority permits it).
    requires: str | None = None
    tags: frozenset[str] = field(default_factory=frozenset)

    def check_value(self, value: Value) -> None:
        """Raise if `value` is the wrong type or outside this setting's own range."""
        # bool is a subclass of int, so check it exactly.
        if type(value) is not self.type:
            raise RegistryError(f"{self.key}: expected {self.type.__name__}, got {value!r}")
        if self.choices is not None and value not in self.choices:
            raise RegistryError(f"{self.key}: {value!r} is not one of {self.choices}")
        if isinstance(value, int) and not isinstance(value, bool):
            if self.minimum is not None and value < self.minimum:
                raise RegistryError(f"{self.key}: {value} is below {self.minimum}")
            if self.maximum is not None and value > self.maximum:
                raise RegistryError(f"{self.key}: {value} is above {self.maximum}")


class Registry:
    def __init__(self) -> None:
        self._defs: dict[str, SettingDef] = {}

    def register(self, d: SettingDef) -> SettingDef:
        if not KEY_RE.match(d.key):
            raise RegistryError(f"{d.key}: keys are '<module>.<name>' in snake_case")
        for word, why in NEVER.items():
            if word in d.key:
                raise RegistryError(f"{d.key} cannot be a setting: {why}")
        if d.key in self._defs:
            raise RegistryError(f"{d.key} is already registered by {self._defs[d.key].owner}")
        if Level.PLATFORM in d.levels:
            raise RegistryError(f"{d.key}: the platform level is the code default, not a level")
        if not d.levels:
            raise RegistryError(f"{d.key}: at least one level must be able to set it")
        if d.setting_class is SettingClass.MEASUREMENT:
            if not d.choices:
                raise RegistryError(f"{d.key}: measurement settings need approved profiles")
            if d.effect is not Effect.NEXT_PERIOD:
                raise RegistryError(f"{d.key}: measurement changes take effect next period")
        if d.requires is not None:
            if d.requires not in self._defs or self._defs[d.requires].type is not bool:
                raise RegistryError(f"{d.key}: requires an already registered boolean setting")
            if d.type is not bool:
                raise RegistryError(f"{d.key}: only boolean settings can have `requires`")
        d.check_value(d.default)
        self._defs[d.key] = d
        return d

    def get(self, key: str) -> SettingDef:
        try:
            return self._defs[key]
        except KeyError:
            raise RegistryError(f"unknown setting {key}") from None

    def __iter__(self) -> Iterator[SettingDef]:
        return iter(sorted(self._defs.values(), key=lambda d: d.key))

    def __contains__(self, key: object) -> bool:
        return key in self._defs


REGISTRY = Registry()


def register(d: SettingDef) -> SettingDef:
    """Add a setting to the global registry. Call at import time from your module's settings.py."""
    return REGISTRY.register(d)
