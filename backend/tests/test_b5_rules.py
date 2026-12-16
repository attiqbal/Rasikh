"""B5 rules that need no database: quiet hours and digest slots (quiet-v1), the concern screen,
the weekly draft (weekly-v1), translation masking (translate-v1), notification data limits and
the B5 settings."""

import json
import uuid
from datetime import UTC, date, datetime

import pytest

from app.modules.ai_gateway.provider import ProviderRequest, ProviderResult
from app.modules.comms import notifier, quiet, screen, translate, weekly
from app.modules.policy import loader
from app.modules.policy.registry import REGISTRY, RegistryError, SettingDef, register
from app.modules.policy.registry import SettingClass as SC
from app.modules.tenancy.scopes import Level

# Doha is UTC+3. 2026-09-06 is a Sunday.
SUN_0900 = datetime(2026, 9, 6, 6, 0, tzinfo=UTC)
WED_2100 = datetime(2026, 9, 9, 18, 0, tzinfo=UTC)
THU_2030 = datetime(2026, 9, 10, 17, 30, tzinfo=UTC)
FRI_1000 = datetime(2026, 9, 11, 7, 0, tzinfo=UTC)


def _local(dt: datetime) -> datetime:
    return dt.astimezone(quiet.SCHOOL_TZ)


def test_quiet_hours_hold_until_morning_and_over_the_weekend() -> None:
    assert not quiet.is_quiet(SUN_0900, 19, 7, True)
    assert quiet.next_allowed(SUN_0900, 19, 7, True) == SUN_0900
    nxt = _local(quiet.next_allowed(WED_2100, 19, 7, True))
    assert (nxt.weekday(), nxt.hour) == (3, 7)  # Thursday 07:00
    # Thursday evening: Friday and Saturday are the weekend, so Sunday 07:00.
    nxt = _local(quiet.next_allowed(THU_2030, 19, 7, True))
    assert (nxt.date(), nxt.hour) == (date(2026, 9, 13), 7)
    assert _local(quiet.next_allowed(FRI_1000, 19, 7, True)).date() == date(2026, 9, 13)
    # With the weekend rule off, Friday morning is fine.
    assert quiet.next_allowed(FRI_1000, 19, 7, False) == FRI_1000


def test_digest_slots_are_after_school_and_skip_the_weekend() -> None:
    d = _local(quiet.digest_slot(SUN_0900, "daily", 19, 7, True))
    assert (d.date(), d.hour) == (date(2026, 9, 6), quiet.DIGEST_HOUR)
    d = _local(quiet.digest_slot(THU_2030, "daily", 19, 7, True))
    assert d.date() == date(2026, 9, 13)  # not Friday or Saturday
    w = _local(quiet.digest_slot(SUN_0900, "weekly", 19, 7, True))
    assert (w.weekday(), w.hour) == (3, quiet.DIGEST_HOUR)
    with pytest.raises(ValueError):
        quiet.digest_slot(SUN_0900, "hourly", 19, 7, True)


def test_school_week_and_send_day() -> None:
    assert quiet.week_start(WED_2100) == date(2026, 9, 6)
    assert quiet.week_start(SUN_0900) == date(2026, 9, 6)
    assert not quiet.send_day_reached(WED_2100, date(2026, 9, 6), "thursday")
    assert quiet.send_day_reached(THU_2030, date(2026, 9, 6), "thursday")
    assert quiet.send_day_reached(SUN_0900, date(2026, 9, 6), "sunday")


@pytest.mark.parametrize("text,reason", [
    ("I'm worried, he said he wants to hurt himself", "self_harm"),
    ("أخشى أنه يفكر في الانتحار", "self_harm"),
    ("Someone hits him on the bus", "abuse"),
    ("ابني يتعرض للتنمر في الفصل", "bullying"),
    ("She is scared to go home after school", "distress"),
])
def test_concern_screen_catches_both_languages(text: str, reason: str) -> None:
    assert screen.concern(text) == reason


@pytest.mark.parametrize("text", [
    "Thank you for the reading homework!",
    "نراجع جدول الضرب في البيت كل يوم",  # multiplication is not a concern
    "He enjoyed the science lesson about magnets",
])
def test_concern_screen_leaves_ordinary_messages(text: str) -> None:
    assert screen.concern(text) is None


def test_weekly_draft_is_deterministic_and_has_no_marks() -> None:
    a, b, c, d = (uuid.uuid4() for _ in range(4))
    dr = weekly.draft("arabic", [a, b, c, d], [b], week_index=3)
    assert dr.next_steps == (b,) and b not in dr.worked_on
    assert len(dr.worked_on) <= weekly.MAX_WORKED_ON
    assert weekly.draft("arabic", [a, b, c, d], [b], week_index=3) == dr
    assert weekly.draft("arabic", [], [], 3).tip_key != weekly.draft("arabic", [], [], 4).tip_key
    for t in weekly.TIPS:
        assert t.ar and t.en and translate.language_of(t.ar) == "ar"
        assert translate.language_of(t.en) == "en"
        assert not any(w in t.en.lower() for w in ("score", "rank", "%", "band"))


class _Echo:
    """A provider that 'translates' by returning a fixed text, keeping what it was sent."""

    model = "echo"

    def __init__(self, reply: str) -> None:
        self.reply = reply
        self.sent: list[ProviderRequest] = []

    def complete(self, request: ProviderRequest) -> ProviderResult:
        self.sent.append(request)
        return ProviderResult(json.dumps({"text": self.reply}), self.model, 10, 10)


def test_translation_masks_names_and_contacts_and_checks_the_language() -> None:
    p = _Echo("شكرًا، [NAME1] قرأ جيدًا اليوم.")
    out = translate.draft(p, "Thanks, Mariam read well today. Call 5551 2345 or a@b.qa",
                          "en", "ar", names=["Mariam"])
    sent = p.sent[0].user
    assert "Mariam" not in sent and "5551" not in sent and "a@b.qa" not in sent
    assert "Mariam" in out and translate.language_of(out) == "ar"
    with pytest.raises(translate.TranslateRefused):
        translate.draft(_Echo("Still English"), "Hello there", "en", "ar")
    with pytest.raises(translate.TranslateRefused):  # concerns never go to an AI
        translate.draft(p, "I think she wants to hurt herself", "en", "ar")
    with pytest.raises(translate.TranslateRefused):
        translate.draft(p, "Hello", "en", "en")


def test_notification_data_is_ids_and_labels_only() -> None:
    assert notifier._clean({"a": "x", "n": 3, "ok": True, "f": 1.5, "none": None}) == {
        "a": "x", "n": 3, "ok": True, "f": 1.5, "none": None}
    with pytest.raises(notifier.NotifyRefused):
        notifier._clean({"body": "x" * (notifier.DATA_MAX_CHARS + 1)})
    with pytest.raises(notifier.NotifyRefused):
        notifier._clean({"obj": {"nested": 1}})  # type: ignore[dict-item]


def test_b5_settings_are_registered_with_safe_defaults() -> None:
    loader.load()
    assert REGISTRY.get("comms.weekly_message").default is True
    assert REGISTRY.get("comms.leaders_see_threads").default is True
    assert REGISTRY.get("comms.quiet_weekend").default is True
    assert REGISTRY.get("portfolio.max_grade").default == 6
    assert REGISTRY.get("portfolio.pupils_can_add").default is False
    for key in ("comms.weekly_message", "portfolio.enabled"):
        assert Level.CLASS in REGISTRY.get(key).levels
    # Never settings: consent and logging are not switches.
    with pytest.raises(RegistryError):
        register(SettingDef(key="portfolio.legal_privacy_off", type=bool, default=False,
                            setting_class=SC.DISPLAY, levels=frozenset({Level.SCHOOL}),
                            owner="test", description="x"))
