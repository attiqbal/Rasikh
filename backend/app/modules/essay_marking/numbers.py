"""Pull numbers out of a typed answer and compare them with a rubric value. Deterministic."""

import re

_NUM = re.compile(
    r"(?P<neg>\(|-|−|–)?\s*\$?\s*(?P<num>\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?|\.\d+)"
    r"\s*(?P<pct>%|percent|bps|bp)?\s*(?P<close>\))?",
    re.IGNORECASE,
)


def extract_numbers(text: str) -> list[float]:
    """Every number in the text. Percentages come back as both 5.25 and 0.0525 forms later."""
    out: list[float] = []
    for m in _NUM.finditer(text):
        raw = m.group("num").replace(",", "")
        try:
            value = float(raw)
        except ValueError:
            continue
        unit = (m.group("pct") or "").lower()
        negative = bool(m.group("neg")) and (m.group("neg") != "(" or bool(m.group("close")))
        if unit in ("bps", "bp"):
            value = value / 100  # basis points -> percent
        out.append(-value if negative else value)
    return out


def number_matches(text: str, value: float, tolerance: float, percent: bool) -> bool:
    """True if the answer states `value` within `tolerance`.

    For a percent value (5.25 means 5.25%), 0.0525 also counts, because both are the same rate.
    """
    candidates = list(extract_numbers(text))
    if percent:
        candidates += [c * 100 for c in candidates if abs(c) < 1.5]
    return any(abs(c - value) <= tolerance + 1e-12 for c in candidates)
