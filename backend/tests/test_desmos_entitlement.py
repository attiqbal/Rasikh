"""Desmos is a paid extra decided on the server; the built-in calculator is never gated."""

from uuid import uuid4

import pytest

from app.config import Settings
from app.core import entitlements


@pytest.mark.parametrize(("setting", "expected"), [("off", False), ("all", True)])
def test_desmos_follows_the_server_setting(setting: str, expected: bool) -> None:
    assert entitlements.has_desmos(Settings(desmos_access=setting), uuid4()) is expected


def test_desmos_is_off_by_default() -> None:
    assert entitlements.has_desmos(Settings(), uuid4()) is False
