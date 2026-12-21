"""Interactive simulations inside lessons (item 22; sources approved by Atif, 21 Dec 2026, D6).

A teacher adds a simulation to a lesson part by naming an approved source and the simulation's
id there; Rasikh builds the embed address itself, so a lesson can never carry an arbitrary URL.
Each source is an authority or school setting (`lessons.simulations_<source>`) so it can be
switched off, for example if its privacy check fails. The embed carries no pupil identifier:
the address is the same for every pupil, and the web page frames it sandboxed with no referrer.

Sources:
- PhET (University of Colorado Boulder), free, HTML5: `phet.colorado.edu/sims/html/<sim>/latest/
  <sim>_all.html?locale=<ar|en>`; the sim id is its address name, such as `faradays-law`.
- GeoGebra, free for schools: `www.geogebra.org/material/iframe/id/<id>/...`; the id is the
  material id from its share link.
"""

import re
from dataclasses import dataclass
from typing import Any

MAX_PER_SECTION = 3
TITLE_MAX = 120


@dataclass(frozen=True)
class Source:
    code: str
    name_en: str
    name_ar: str
    setting: str
    ref: re.Pattern[str]
    host: str

    def url(self, ref: str, language: str) -> str:
        lang = "ar" if language == "ar" else "en"
        if self.code == "phet":
            return f"https://{self.host}/sims/html/{ref}/latest/{ref}_all.html?locale={lang}"
        return (f"https://{self.host}/material/iframe/id/{ref}/width/800/height/600"
                "/border/888888/rc/false/ai/false/sdz/false/smb/false/stb/false/stbh/false"
                "/ld/false/sri/false")


SOURCES: dict[str, Source] = {
    "phet": Source("phet", "PhET Interactive Simulations", "محاكاة فِت التفاعلية",
                   "lessons.simulations_phet", re.compile(r"[a-z0-9]+(?:-[a-z0-9]+){0,8}"),
                   "phet.colorado.edu"),
    "geogebra": Source("geogebra", "GeoGebra", "جيوجبرا", "lessons.simulations_geogebra",
                       re.compile(r"[A-Za-z0-9]{4,16}"), "www.geogebra.org"),
}
HOSTS = tuple(s.host for s in SOURCES.values())


class BadSimulation(ValueError):
    pass


def clean(raw: Any) -> list[dict[str, Any]]:
    """Check a lesson part's simulations: [{source, ref, title?: {ar?, en?}}]."""
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise BadSimulation("simulations is a list")
    if len(raw) > MAX_PER_SECTION:
        raise BadSimulation(f"at most {MAX_PER_SECTION} simulations in one part")
    out = []
    for item in raw:
        if not isinstance(item, dict):
            raise BadSimulation("a simulation is an object")
        src = SOURCES.get(str(item.get("source")))
        if src is None:
            raise BadSimulation("simulations come only from an approved source")
        ref = item.get("ref")
        if not isinstance(ref, str) or not src.ref.fullmatch(ref):
            raise BadSimulation(f"not a {src.name_en} simulation id")
        title: dict[str, str] = {}
        for lang, val in (item.get("title") or {}).items():
            if lang not in ("ar", "en") or not isinstance(val, str):
                raise BadSimulation("a simulation title is {ar?, en?}")
            if len(val) > TITLE_MAX:
                raise BadSimulation(f"a simulation title is at most {TITLE_MAX} characters")
            if val.strip():
                title[lang] = val.strip()
        out.append({"source": src.code, "ref": ref, "title": title or None})
    return out


def embeds(items: list[dict[str, Any]], allowed: set[str]) -> list[dict[str, Any]]:
    """What a screen shows: one entry per simulation whose source is switched on."""
    out = []
    for s in items:
        src = SOURCES.get(s.get("source", ""))
        if src is None or src.code not in allowed:
            continue
        out.append({"source": src.code, "source_name": {"en": src.name_en, "ar": src.name_ar},
                    "title": s.get("title"), "url_en": src.url(s["ref"], "en"),
                    "url_ar": src.url(s["ref"], "ar")})
    return out
