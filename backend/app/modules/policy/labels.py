"""Plain names for the settings, in English and Arabic (labels.json).

The registry holds each setting's rule and its English description. The people who set policy
read a screen, so every setting also has a short name in both languages, an Arabic description,
a group, and words for any choice that is a code. A test fails when a registered setting has no
label, so a new setting cannot reach the screen as a bare key."""

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

PATH = Path(__file__).with_name("labels.json")


@lru_cache
def _all() -> dict[str, dict[str, Any]]:
    data: dict[str, dict[str, Any]] = json.loads(PATH.read_text(encoding="utf-8"))
    return data


def group_order() -> list[str]:
    return list(_all()["groups"])


def label(key: str) -> dict[str, Any]:
    """Name, Arabic description, group and choice words for one setting."""
    entry = _all()["settings"].get(key, {})
    prefix = key.split(".", 1)[0]
    group = _all()["groups"].get(prefix, [prefix, prefix])
    return {"name": entry.get("name", key), "name_ar": entry.get("name_ar", key),
            "description_ar": entry.get("description_ar"),
            "group": {"key": prefix, "name": group[0], "name_ar": group[1]},
            "choice_labels": {code: {"name": words[0], "name_ar": words[1]}
                              for code, words in entry.get("choices", {}).items()}}
