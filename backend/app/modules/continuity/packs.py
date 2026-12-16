"""pack-v1: a printable, offline lesson pack for a class over some days.

One self-contained HTML file: no scripts, no fonts or images fetched from the network, so it
opens on any device without internet, saves to a phone, and prints from any browser (one lesson
per page). Arabic first, right to left; English lessons run left to right inside the same file.
Every text comes from the lessons and is escaped. No pupil data: a pack is per class.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from html import escape

from app.modules.continuity.ports import LessonContent

VERSION = "pack-v1"

LABELS = {
    "ar": {"title": "حزمة دروس", "class": "الصف", "days": "الأيام", "subject": "المادة",
           "standards": "المعايير", "howto": "اقرأ كل درس بهدوء، وأجب في دفترك، وأحضر "
           "دفترك إلى معلمك عند العودة.", "lesson": "الدرس"},
    "en": {"title": "Lesson pack", "class": "Class", "days": "Days", "subject": "Subject",
           "standards": "Standards", "howto": "Read each lesson calmly, answer in your "
           "exercise book, and bring it to your teacher when school reopens.",
           "lesson": "Lesson"},
}

CSS = """
*{box-sizing:border-box}
body{font-family:"Noto Naskh Arabic","Amiri","Segoe UI",Tahoma,Arial,sans-serif;
line-height:1.7;margin:0;padding:1.5rem;color:#111;background:#fff;font-size:18px}
header{border-block-end:2px solid #111;margin-block-end:1rem;padding-block-end:.5rem}
h1{font-size:1.6rem;margin:0 0 .25rem}h2{font-size:1.35rem;margin:0 0 .5rem}
h3{font-size:1.1rem;margin:1rem 0 .25rem}
.meta{margin:0;padding:0;list-style:none}.meta li{margin:.1rem 0}
.lesson{padding-block:1rem;border-block-end:1px solid #999}
.tags{font-size:.9rem;color:#333}
.body{white-space:pre-wrap}
.lines{border-block-end:1px solid #777;height:2rem}
@media print{body{padding:0;font-size:14pt}.lesson{break-after:page;border:0}
a{color:#000;text-decoration:none}}
"""


@dataclass(frozen=True)
class Pack:
    html: bytes
    lesson_count: int
    tags: tuple[str, ...]


def _labels(language: str) -> list[str]:
    return ["ar", "en"] if language == "both" else [language]


def _head_lines(langs: Sequence[str], class_name: str, start: date, end: date) -> str:
    out = []
    for lang in langs:
        lab = LABELS[lang]
        direction = "rtl" if lang == "ar" else "ltr"
        out.append(
            f'<div lang="{lang}" dir="{direction}"><h1>{escape(lab["title"])}</h1>'
            f'<ul class="meta"><li>{escape(lab["class"])}: {escape(class_name)}</li>'
            f'<li>{escape(lab["days"])}: {start.isoformat()} – {end.isoformat()}</li></ul>'
            f'<p>{escape(lab["howto"])}</p></div>')
    return "".join(out)


def _lesson(n: int, lesson: LessonContent, langs: Sequence[str]) -> str:
    lang = lesson.language if lesson.language in LABELS else "ar"
    direction = "rtl" if lang == "ar" else "ltr"
    lab = LABELS[lang]
    codes = sorted({t.standard_code for t in lesson.tags})
    parts = [f'<section class="lesson" lang="{lang}" dir="{direction}">',
             f'<h2>{escape(lab["lesson"])} {n}: {escape(lesson.title)}</h2>',
             f'<p class="tags">{escape(lab["subject"])}: {escape(lesson.subject)} · '
             f'{lesson.day.isoformat()}'
             + (f' · {escape(lab["standards"])}: {escape(", ".join(codes))}' if codes else "")
             + "</p>"]
    for s in lesson.sections:
        s_lang = s.language if s.language in LABELS else lang
        s_dir = "rtl" if s_lang == "ar" else "ltr"
        heading = s.heading_ar if s_lang == "ar" else s.heading_en
        if "both" in langs or len(langs) > 1:
            heading = f"{s.heading_ar} / {s.heading_en}"
        parts.append(f'<div lang="{s_lang}" dir="{s_dir}"><h3>{escape(heading)}</h3>'
                     f'<p class="body">{escape(s.body)}</p></div>')
    parts.append('<div class="lines"></div><div class="lines"></div><div class="lines"></div>')
    parts.append("</section>")
    return "".join(parts)


def render(class_name: str, start: date, end: date, language: str,
           lessons: Sequence[LessonContent]) -> Pack:
    """`language`: "ar", "en" or "both" (the pack's own labels; each lesson keeps its own
    language and direction). Lessons appear by day, then title."""
    langs = _labels(language)
    first = langs[0]
    ordered = sorted(lessons, key=lambda x: (x.day, x.subject, x.title))
    body = "".join(_lesson(i + 1, lesson, langs) for i, lesson in enumerate(ordered))
    doc = (f'<!DOCTYPE html><html lang="{first}" dir="{"rtl" if first == "ar" else "ltr"}">'
           '<head><meta charset="utf-8">'
           '<meta name="viewport" content="width=device-width,initial-scale=1">'
           f'<meta name="generator" content="Rasikh {VERSION}">'
           f'<title>{escape(LABELS[first]["title"])} – {escape(class_name)}</title>'
           f'<style>{CSS}</style></head><body>'
           f'<header>{_head_lines(langs, class_name, start, end)}</header>'
           f'<main>{body}</main></body></html>')
    tags = tuple(sorted({f"{t.framework_id}:{t.standard_code}"
                         for lesson in ordered for t in lesson.tags}))
    return Pack(doc.encode("utf-8"), len(ordered), tags)
