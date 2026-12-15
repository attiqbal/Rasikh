"""Lesson templates. `rosenshine-v1` (content/lessons/rosenshine-v1.json) follows Rosenshine's
Principles of Instruction (2012) and the EEF's guidance on explicit teaching; `free-v1` is one
free section for schools and teachers who plan another way. Both are versioned and stored on each
lesson version (invariant 3)."""

import json
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any

PATH = Path(__file__).resolve().parents[4] / "content" / "lessons" / "rosenshine-v1.json"
ROSENSHINE = "rosenshine-v1"
FREE = "free-v1"
TEMPLATES = (ROSENSHINE, FREE)


@dataclass(frozen=True)
class SectionDef:
    code: str
    core: bool
    has_checks: bool
    suggested_minutes: int
    title_ar: str
    title_en: str
    guide_ar: str
    guide_en: str


@dataclass(frozen=True)
class Template:
    version: str
    sections: tuple[SectionDef, ...]
    source: str | None = None
    text_status: str = "verified"

    def section(self, code: str) -> SectionDef | None:
        return next((s for s in self.sections if s.code == code), None)

    @property
    def codes(self) -> tuple[str, ...]:
        return tuple(s.code for s in self.sections)


FREE_TEMPLATE = Template(FREE, (SectionDef(
    "plan", core=True, has_checks=True, suggested_minutes=45,
    title_ar="خطة الدرس", title_en="Lesson plan",
    guide_ar="اكتب خطة الدرس بالطريقة التي تناسبك ومدرستك.",
    guide_en="Write the lesson plan in the way that suits you and your school."),))


@cache
def _rosenshine() -> Template:
    data = json.loads(PATH.read_text(encoding="utf-8"))
    return Template(data["version"], tuple(SectionDef(
        s["code"], s["core"], s["check_prompts"], s["suggested_minutes"], s["title"]["ar"],
        s["title"]["en"], s["guide"]["ar"], s["guide"]["en"]) for s in data["sections"]),
        source=data["source"], text_status=data["text_status"])


def get(version: str) -> Template:
    if version == ROSENSHINE:
        return _rosenshine()
    if version == FREE:
        return FREE_TEMPLATE
    raise KeyError(version)


def template_json(t: Template) -> dict[str, Any]:
    return {"version": t.version, "source": t.source, "text_status": t.text_status,
            "sections": [{"code": s.code, "core": s.core, "checks": s.has_checks,
                          "suggested_minutes": s.suggested_minutes,
                          "title": {"ar": s.title_ar, "en": s.title_en},
                          "guide": {"ar": s.guide_ar, "en": s.guide_en}}
                         for s in t.sections]}
