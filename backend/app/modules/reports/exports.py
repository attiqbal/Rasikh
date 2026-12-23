"""CSV and print-ready pages. Every export comes from a reported snapshot (the service refuses a
placeholder preview before it gets here), and every page carries the snapshot's method version,
settings fingerprint and any "locally configured" stamp, so a printed page can be explained.

Pages are plain HTML with no scripts, Arabic right to left and English left to right, for the
browser's print dialog. Arabic wording here is Rasikh's own and needs a native review.
"""

import csv
import io
from collections.abc import Sequence
from html import escape
from typing import Any

from app.modules.standards import subjects

PACK_COLUMNS = ("pupil", "standard", "band", "band_range", "answers_scored", "correct",
                "below_minimum", "too_few_answers", "profile", "method")

STATUS = {
    "secure": ("Secure", "متمكّن"),
    "working_towards": ("Working towards", "في طريقه إلى التمكّن"),
    "needs_support": ("Needs more support", "يحتاج إلى دعم إضافي"),
}

_CSS = ("body{font-family:system-ui,'Noto Naskh Arabic',sans-serif;margin:2rem}"
        "table{border-collapse:collapse;width:100%}td,th{border:1px solid #999;padding:.3rem;"
        "text-align:start}.stamp{border:2px solid #a00;padding:.5rem;margin:.5rem 0}"
        "section{margin-block-end:2rem}@media print{a{display:none}}")


def _safe_cell(v: object) -> str:
    """Neutralise spreadsheet formulas in exported text (CSV injection)."""
    s = "" if v is None else str(v)
    return "'" + s if s[:1] in ("=", "+", "-", "@", "\t", "\r") else s


def pack_csv(rows: Sequence[dict[str, Any]], header: dict[str, Any]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow([f"# {_subject(header)[0]}, {header['period']['name_en']} {header['school_year']}",
                f"snapshot {header['snapshot_id']} v{header['version']}",
                f"method {header['method_version']}",
                f"settings {header['settings_fingerprint']}"])
    if header.get("stamp_en"):
        w.writerow([f"# {header['stamp_en']}"])
    w.writerow(PACK_COLUMNS)
    for r in rows:
        w.writerow([_safe_cell(r[c]) for c in PACK_COLUMNS])
    return buf.getvalue()


def _subject(h: dict[str, Any]) -> tuple[str, str]:
    """The report's subject in English and Arabic."""
    s = subjects.get(h["subject"])
    return s.name_en, s.name_ar


def _pct(x: float | None) -> str:
    return "" if x is None else f"{round(100 * x)}%"


def _range(r: Sequence[float | None]) -> str:
    return "" if r[0] is None or r[1] is None else f"{_pct(r[0])}–{_pct(r[1])}"


def _footer(h: dict[str, Any]) -> str:
    stamp = ""
    if h.get("stamp_en"):
        stamp = (f'<p class="stamp" dir="ltr">{escape(h["stamp_en"])}</p>'
                 f'<p class="stamp" dir="rtl" lang="ar">{escape(h["stamp_ar"])}</p>')
    return (f'{stamp}<p dir="ltr"><small>Snapshot {escape(h["snapshot_id"])} v{h["version"]}'
            f' · {escape(h["method_version"])} · settings {escape(h["settings_fingerprint"])}'
            f' · taken {escape(h["taken_at"])}</small></p>')


def pack_html(pack: dict[str, Any]) -> str:
    """The teacher evidence pack: class figures only, no pupil names."""
    w = pack.get("whole_class") or {}
    rows = "".join(
        f'<tr><td>{escape(s["code"])}</td><td>{s["pupils_with_result"]}</td>'
        f'<td>{_pct(s["mean_share"])}</td><td>{_range(s["range"])}</td>'
        f'<td>{s["below_minimum"]}</td><td>{"small group" if s["small_group"] else ""}</td></tr>'
        for s in pack["by_standard"])
    g = pack["progress"]
    gain = escape(g.get("note") or "") if g.get("mean_gain") is None else (
        f'Mean gain {_pct(g["mean_gain"])} (range {_range(g["range"])}) over '
        f'{g["matched_pupils"]} pupils measured on the same standards in both periods.')
    loop = pack["support_loop"]
    integ = pack.get("integrity") or {}
    subject_en, subject_ar = (escape(x) for x in _subject(pack))
    return f"""<!DOCTYPE html>
<html lang="en" dir="ltr"><head><meta charset="utf-8">
<title>Evidence pack: {escape(pack["class_name"])}</title><style>{_CSS}</style></head><body>
<section dir="ltr"><h1>Class evidence pack: {escape(pack["class_name"])} (grade {pack["grade"]}),
{subject_en}</h1><p>{escape(pack["period"]["name_en"])}, {pack["school_year"]}. Supervised checks
only.</p>
<p>Pupils on roster {w.get("roster", 0)}, sat {w.get("sat", 0)}, with results
{w.get("pupils_with_result", 0)}. Mean share correct {_pct(w.get("mean_share"))}
(range {_range(w.get("range", [None, None]))}). Below the minimum: {w.get("below_minimum", 0)}.
</p>
<table><thead><tr><th>Standard</th><th>Pupils</th><th>Mean</th><th>Range</th>
<th>Below minimum</th><th></th></tr></thead><tbody>{rows}</tbody></table>
<h2>Progress</h2><p>{gain}</p>
<h2>Catch-up and re-check</h2><p>{loop["pupils_below_minimum"]} pupils below the minimum;
{loop["with_catch_up_focus"]} with catch-up focus; {loop["rechecked"]} re-checked;
{loop["standards_met_at_recheck"]} standards met at re-check. {escape(loop["note"])}</p>
<h2>How far to trust these figures</h2><p>Unsupervised sittings left out
{integ.get("unsupervised_sittings", 0)}; excluded by the school
{sum(integ.get("excluded_by_school", {}).values())}; flagged {integ.get("flagged_sittings", 0)};
retakes not counted {integ.get("retakes", 0)}; rapid guesses not scored
{integ.get("rapid_guesses_not_scored", 0)}; median time per item
{integ.get("median_time_per_item_ms") or "–"} ms.</p>
<p>{escape(pack["licence_note"])}</p></section>
<section dir="rtl" lang="ar"><h1>ملف أدلة الصف: {escape(pack["class_name"])}، {subject_ar}</h1>
<p>{escape(pack["period"]["name_ar"])}، {pack["school_year"]}. الاختبارات المراقَبة فقط.</p>
<p>عدد الطلبة في الصف {w.get("roster", 0)}، أدّوا الاختبار {w.get("sat", 0)}، دون الحد الأدنى
{w.get("below_minimum", 0)}.</p></section>
{_footer(pack)}</body></html>"""


def parent_html(report: dict[str, Any]) -> str:
    langs = report["languages"]
    parts = []
    for lang in ("ar", "en"):
        if lang not in langs:
            continue
        ar = lang == "ar"
        rows = "".join(
            f'<tr><td>{escape(s["code"])}</td>'
            f'<td>{escape((s.get("title_ar") if ar else s.get("title_en")) or "")}</td>'
            f'<td>{escape(STATUS[s["status"]][1 if ar else 0])}</td>'
            f'<td>{s["band"]}</td><td>{"✓" if s["focus_now"] else ""}</td></tr>'
            for s in report["standards"])
        head = ("<th>المعيار</th><th></th><th>الوضع</th><th>المستوى</th><th>تركيز حالي</th>"
                if ar else "<th>Standard</th><th></th><th>Where now</th><th>Band</th>"
                           "<th>Focus now</th>")
        title = "تقرير ولي الأمر" if ar else "Report for parents"
        comma = "، " if ar else ", "
        period = report["period"]["name_ar" if ar else "name_en"]
        note = report["note_ar" if ar else "note_en"]
        subject = _subject(report)[1 if ar else 0]
        parts.append(
            f'<section dir="{"rtl" if ar else "ltr"}" lang="{lang}"><h1>{title}: '
            f'{escape(report["name"])}</h1><p>{escape(subject)}{comma}{escape(period)}{comma}'
            f'{report["school_year"]}</p>'
            f'<table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>'
            f'<p>{escape(note)}</p></section>')
    return (f'<!DOCTYPE html><html lang="{langs[0]}" dir="{"rtl" if langs[0] == "ar" else "ltr"}">'
            f'<head><meta charset="utf-8"><title>{escape(report["name"])}</title>'
            f'<style>{_CSS}</style></head><body>{"".join(parts)}{_footer(report)}</body></html>')
