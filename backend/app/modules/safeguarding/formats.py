"""Individual educational plan formats (LIC-7).

MoEHE requires an approved individual educational plan for each voucher pupil with a disability
(voucher policy, Nov 2026), but its form is not published. `rasikh-iep-placeholder-v1` holds
the sections that individual plans commonly share (strengths, needs, measurable goals tied to
standards, accommodations, provision, the family's and the pupil's views). It is labelled a
placeholder: when the ministry's form is obtained, add it as a new format key and map the
sections; plans keep the format they were written in.

Arabic labels are Rasikh translations and need review by an Arabic-speaking special needs lead.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

PLACEHOLDER = "rasikh-iep-placeholder-v1"
MAX_TEXT = 2000
MAX_ITEMS = 12


@dataclass(frozen=True)
class Section:
    key: str
    kind: str  # text | list | goals | provision
    required: bool
    label_en: str
    label_ar: str


FORMATS: dict[str, tuple[Section, ...]] = {
    PLACEHOLDER: (
        Section("strengths", "text", True, "Strengths and interests", "نقاط القوة والاهتمامات"),
        Section("needs", "text", True, "What the pupil needs help with",
                "ما يحتاج الطالب إلى المساعدة فيه"),
        Section("goals", "goals", True, "Measurable goals", "أهداف قابلة للقياس"),
        Section("accommodations", "list", True, "Classroom and assessment accommodations",
                "التسهيلات في الصف وفي التقييم"),
        Section("provision", "provision", False, "Support provided, by whom and how often",
                "الدعم المقدم ومن يقدمه وكم مرة"),
        Section("family_view", "text", False, "The family's view", "رأي الأسرة"),
        Section("pupil_view", "text", False, "The pupil's view", "رأي الطالب"),
    ),
}

PLACEHOLDER_FORMATS = frozenset({PLACEHOLDER})


class FormatError(ValueError):
    pass


def _text(v: Any, where: str) -> str:
    if not isinstance(v, str) or not v.strip():
        raise FormatError(f"{where} needs text")
    if len(v) > MAX_TEXT:
        raise FormatError(f"{where} is too long")
    return v.strip()


def clean(format_key: str, raw: Mapping[str, Any]) -> dict[str, Any]:
    """Validate a draft's sections; unknown keys are refused. Drafts may be incomplete."""
    if format_key not in FORMATS:
        raise FormatError("unknown plan format")
    known = {s.key: s for s in FORMATS[format_key]}
    out: dict[str, Any] = {}
    for key, value in raw.items():
        s = known.get(key)
        if s is None:
            raise FormatError(f"unknown section {key}")
        if value in (None, "", []):
            continue
        if s.kind == "text":
            out[key] = _text(value, key)
        elif s.kind == "list":
            if not isinstance(value, list) or len(value) > MAX_ITEMS:
                raise FormatError(f"{key} must be a list of at most {MAX_ITEMS}")
            out[key] = [_text(v, key) for v in value]
        elif s.kind == "goals":
            if not isinstance(value, list) or len(value) > MAX_ITEMS:
                raise FormatError(f"{key} must be a list of at most {MAX_ITEMS}")
            goals = []
            for g in value:
                if not isinstance(g, Mapping):
                    raise FormatError("each goal is an object")
                goals.append({"goal": _text(g.get("goal"), "goal"),
                              "measure": _text(g.get("measure"), "how progress is measured"),
                              # A Qatar standard code where the goal is curricular (MOE-1).
                              "standard_code": (str(g["standard_code"])[:40]
                                                if g.get("standard_code") else None),
                              "review_on": (str(g["review_on"])[:10]
                                            if g.get("review_on") else None)})
            out[key] = goals
        else:  # provision
            if not isinstance(value, list) or len(value) > MAX_ITEMS:
                raise FormatError(f"{key} must be a list of at most {MAX_ITEMS}")
            out[key] = [{"what": _text(p.get("what"), "support"),
                         "who": _text(p.get("who"), "who gives it"),
                         "how_often": _text(p.get("how_often"), "how often")}
                        for p in value if isinstance(p, Mapping)]
    return out


def shape(format_key: str) -> list[dict[str, Any]]:
    """The format's sections in order, for the form that writes a plan."""
    return [{"key": s.key, "kind": s.kind, "required": s.required, "label_en": s.label_en,
             "label_ar": s.label_ar} for s in FORMATS[format_key]]


def missing(format_key: str, sections: Mapping[str, Any]) -> list[str]:
    """Required sections still empty; a plan is ready only when this is empty."""
    return [s.key for s in FORMATS[format_key] if s.required and not sections.get(s.key)]


def export(format_key: str, sections: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Sections in the format's order with both labels, for printing or the ministry."""
    return [{"key": s.key, "label_en": s.label_en, "label_ar": s.label_ar,
             "value": sections.get(s.key)} for s in FORMATS[format_key]]
