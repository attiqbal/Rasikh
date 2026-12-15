"""B12 settings: safe defaults for children's handwriting and voice."""

from app.modules.policy import loader
from app.modules.policy.registry import REGISTRY
from app.modules.tenancy.scopes import Level


def test_b12_settings_are_registered_with_safe_defaults() -> None:
    loader.load()
    voice = REGISTRY.get("experience.voice_staff_cloud")
    assert voice.default is False
    assert Level.CLASS not in voice.levels
    assert REGISTRY.get("experience.handwriting_recognition").default is True
    large = REGISTRY.get("experience.large_type_max_grade")
    assert large.default == 2
    assert large.minimum == 0
    assert large.maximum == 6
