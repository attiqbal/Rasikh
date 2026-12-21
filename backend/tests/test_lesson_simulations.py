# ruff: noqa: F811  (fixtures are imported)
"""Simulations in lessons (item 22, D6): only PhET and GeoGebra, by id, never a free URL; each
source is a school setting; pupils get embed addresses with no pupil data in them."""

import json

import pytest

import tests.test_learner_profile_service as base
from app.modules.lessons import simulations
from app.modules.lessons.service import Refused
from app.modules.tenancy.scopes import Level
from tests.b2_support import B2, b2  # noqa: F401
from tests.test_b2_lessons import NOW, TODAY, _full_sections, _lesson
from tests.test_learner_profile_service import _set, world  # noqa: F401

PHET = {"source": "phet", "ref": "faradays-law", "title": {"ar": "قانون فاراداي"}}
GGB = {"source": "geogebra", "ref": "aBc123XyZ"}


def _with(*sims: dict[str, object]) -> list[dict[str, object]]:
    secs = _full_sections()
    secs[0] = {**secs[0], "simulations": list(sims)}
    return secs


@pytest.mark.parametrize("bad", [
    {"source": "youtube", "ref": "abc"},
    {"source": "phet", "ref": "https://evil.example/x"},
    {"source": "phet", "ref": "../../x"},
    {"source": "geogebra", "ref": "a b"},
    {"source": "geogebra", "ref": "abc\"onload=1"},
])
def test_only_approved_sources_by_id(bad: dict[str, str]) -> None:
    with pytest.raises(simulations.BadSimulation):
        simulations.clean([bad])
    with pytest.raises(simulations.BadSimulation):
        simulations.clean([PHET, PHET, PHET, PHET])  # at most three in one part


def test_embed_addresses_are_built_by_rasikh() -> None:
    [e] = simulations.embeds(simulations.clean([PHET]), {"phet"})
    assert e["url_ar"] == ("https://phet.colorado.edu/sims/html/faradays-law/latest/"
                           "faradays-law_all.html?locale=ar")
    assert e["url_en"].endswith("locale=en")
    [g] = simulations.embeds(simulations.clean([GGB]), {"geogebra"})
    assert g["url_en"].startswith("https://www.geogebra.org/material/iframe/id/aBc123XyZ/")
    assert simulations.embeds(simulations.clean([GGB]), {"phet"}) == []


def test_pupils_see_simulations_and_schools_can_switch_a_source_off(b2: B2) -> None:
    svc, w = b2.lessons, b2.w
    lid = _lesson(b2, "sim-1", sections=_with(PHET, GGB))
    svc.publish(w.teacher, lid, NOW)
    p = svc.plan(w.teacher, base.CLASS, lid, planned_for=TODAY, client_key="sp-1", now=NOW)
    view = svc.pupil_lesson(w.pupils[0], base.CLASS, p.id, TODAY)
    sec = next(s for s in view["sections"] if s["code"] == "independent_practice")
    assert [e["source"] for e in sec["simulation_embeds"]] == ["phet", "geogebra"]
    assert str(w.pupils[0]) not in json.dumps(sec)  # no pupil data in the embed
    _set(w, "lessons.simulations_geogebra", Level.SCHOOL, base.SCHOOL, False)
    view = svc.pupil_lesson(w.pupils[0], base.CLASS, p.id, TODAY)
    sec = next(s for s in view["sections"] if s["code"] == "independent_practice")
    assert [e["source"] for e in sec["simulation_embeds"]] == ["phet"]
    with pytest.raises(Refused):  # and teachers cannot add one while it is off
        _lesson(b2, "sim-2", sections=_with(GGB))
