"""Generated data for the national demo (design: "built and shown on generated data for 40 to 60
fictional schools across regions and curricula"). SYNTHETIC: none of it is real.

Everything is drawn from a seeded random generator, so a seed always gives the same schools and
figures. Schools are named "Demo school NN"; regions are Qatar's municipalities, used only as
labels. Real releases never read anything made here, and generated releases are labelled
synthetic in the database, the API and on every screen.

The generator plants the patterns the demo should show, so each gap rule has something to find:
one standard per grade that is weak everywhere, one weak only in one curriculum, a gap between
native-speaker and additional-language pupils that widens, regions with flat or falling trends,
two schools with low participation, and small schools and regions whose figures are hidden.
"""

import math
import random
import statistics
import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from app.modules.national.inputs import GroupFigure, Period, SchoolInput

GENERATOR_VERSION = "synthetic-demo-v1"
PROFILE_KEY = "synthetic-demo-8-v1"
NAMESPACE = uuid.UUID("6f1d3c2a-7f0e-4b1a-9c55-2d1f0a6e5b10")
Z95 = 1.959964
MINIMUM_SHARE = 0.5  # below this share a pupil is below the expected band (demo profile)
ITEMS_PER_STANDARD = 4
STANDARDS_PER_PUPIL = 4  # matrix sampling: each pupil sits a share of the standards

# (code, English, Arabic, schools, trend per period). Municipalities as labels only.
REGIONS = (
    ("doha", "Doha", "الدوحة", 14, 0.5),
    ("al_rayyan", "Al Rayyan", "الريان", 12, 0.45),
    ("al_wakrah", "Al Wakrah", "الوكرة", 6, 0.0),
    ("al_daayen", "Al Daayen", "الضعاين", 5, 0.45),
    ("umm_salal", "Umm Salal", "أم صلال", 4, 0.5),
    ("al_khor", "Al Khor and Al Thakhira", "الخور والذخيرة", 3, -0.30),
    ("al_shamal", "Al Shamal", "الشمال", 2, 0.3),
    ("al_shahaniya", "Al Shahaniya", "الشحانية", 2, 0.3),
)
# (curriculum, weight, ability effect, share of additional-language pupils, voucher chance)
CURRICULA = (
    ("national", 14, 0.10, 0.08, 0.7),
    ("british", 10, 0.05, 0.55, 0.25),
    ("american", 9, 0.0, 0.55, 0.25),
    ("indian", 6, -0.05, 0.65, 0.2),
    ("ib", 4, 0.10, 0.6, 0.1),
    ("french", 3, -0.05, 0.6, 0.1),
    ("other", 2, -0.10, 0.6, 0.2),
)
PERIODS = (
    Period(2026, 1, "Semester 1, 2026-27", "الفصل الدراسي الأول 2026-2027"),
    Period(2026, 2, "Semester 2, 2026-27", "الفصل الدراسي الثاني 2026-2027"),
    Period(2027, 1, "Semester 1, 2027-28", "الفصل الدراسي الأول 2027-2028"),
)
GRADES = (4, 5, 6)


@dataclass(frozen=True)
class DemoSchool:
    id: uuid.UUID
    number: int
    region: str
    curriculum: str
    voucher: bool
    effect: float
    additional_share: float
    size: Mapping[int, int]  # grade -> roster
    participation: float


def region_id(code: str) -> uuid.UUID:
    return uuid.uuid5(NAMESPACE, f"region:{code}")


def labels(schools: Sequence[DemoSchool]) -> dict[str, dict[str, dict[str, str]]]:
    """Display names; each school also carries its region (for the region view)."""
    return {
        "regions": {str(region_id(c)): {"en": en, "ar": ar} for c, en, ar, _, _ in REGIONS},
        "schools": {str(s.id): {"en": f"Demo school {s.number:02d}",
                                "ar": f"مدرسة تجريبية {s.number:02d}",
                                "region": str(region_id(s.region))} for s in schools},
    }


def schools(seed: int) -> list[DemoSchool]:
    rng = random.Random(f"{GENERATOR_VERSION}:{seed}:schools")  # noqa: S311 (demo data)
    weights = [w for _, w, *_ in CURRICULA]
    out: list[DemoSchool] = []
    n = 0
    for code, _, _, count, _ in REGIONS:
        for _ in range(count):
            n += 1
            cur = rng.choices(CURRICULA, weights=weights)[0]
            small = n in (7, 23)  # two small schools: their figures are hidden
            size = {g: rng.randint(5, 9) if small else rng.randint(18, 75) for g in GRADES}
            low = n in (11, 30)  # two schools with low participation
            out.append(DemoSchool(
                id=uuid.uuid5(NAMESPACE, f"school:{seed}:{n}"), number=n, region=code,
                curriculum=cur[0], voucher=rng.random() < cur[4],
                effect=rng.gauss(cur[2], 0.35), additional_share=cur[3],
                size=size, participation=rng.uniform(0.55, 0.68) if low
                else rng.uniform(0.84, 0.99)))
    return out


def _sigmoid(x: float) -> float:
    return 1 / (1 + math.exp(-x))


def _mean_range(shares: Sequence[float]) -> tuple[float | None, float | None, float | None]:
    if not shares:
        return None, None, None
    m = statistics.fmean(shares)
    if len(shares) < 2:
        return m, None, None
    half = Z95 * statistics.stdev(shares) / math.sqrt(len(shares))
    return m, max(0.0, m - half), min(1.0, m + half)


def _wilson(k: int, n: int) -> tuple[float | None, float | None]:
    if n == 0:
        return None, None
    p = k / n
    d = 1 + Z95 ** 2 / n
    c = (p + Z95 ** 2 / (2 * n)) / d
    h = Z95 * math.sqrt(p * (1 - p) / n + Z95 ** 2 / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


@dataclass
class _Pupil:
    track: str
    results: dict[uuid.UUID, int]  # standard -> correct out of ITEMS_PER_STANDARD


def _figure(grade: int | None, track: str | None, standard: uuid.UUID | None, roster: int,
            sat: int, pupils: Sequence[_Pupil], integrity: Mapping[str, int] | None = None
            ) -> GroupFigure:
    shares, below = [], 0
    for p in pupils:
        res = {standard: p.results[standard]} if standard else p.results
        shares.append(sum(res.values()) / (ITEMS_PER_STANDARD * len(res)))
        below += any(c / ITEMS_PER_STANDARD < MINIMUM_SHARE for c in res.values())
    m, lo, hi = _mean_range(shares)
    blo, bhi = _wilson(below, len(pupils))
    return GroupFigure(grade, track, standard, roster, sat, len(pupils), m, lo, hi, below, blo,
                       bhi, dict(integrity or {}))


def _integrity(rng: random.Random, sat: int) -> dict[str, int]:
    return {"unsupervised_sittings": 0, "not_finished": rng.randint(0, max(1, sat // 25)),
            "flagged_sittings": rng.randint(0, max(1, sat // 40)),
            "retakes": rng.randint(0, 2), "left_class": rng.randint(0, 2),
            "rapid_guesses_not_scored": rng.randint(0, max(1, sat // 10)),
            "excluded_by_school": rng.randint(0, 2)}


def school_input(seed: int, school: DemoSchool, period_index: int,
                 standards: Mapping[int, Sequence[uuid.UUID]]) -> SchoolInput:
    """One school's national-check aggregates for one period, as WS5 would send them."""
    # Seeded so a seed always gives the same demo; not for anything secret.
    rng = random.Random(  # noqa: S311
        f"{GENERATOR_VERSION}:{seed}:{school.number}:{period_index}")
    trend = next(t for c, *_, t in REGIONS if c == school.region)
    figures: list[GroupFigure] = []
    all_pupils: list[_Pupil] = []
    school_roster = school_sat = 0
    for grade in GRADES:
        stds = list(standards.get(grade, ()))
        if not stds:
            continue
        roster = school.size[grade]
        sat = max(1, round(roster * school.participation))
        pupils = []
        for _ in range(sat):
            track = "additional" if rng.random() < school.additional_share else "native"
            ability = rng.gauss(0, 1) + school.effect + trend * period_index
            if track == "additional":
                ability -= 0.9 + 0.2 * period_index  # the track gap widens each period
            taken = rng.sample(stds, min(STANDARDS_PER_PUPIL, len(stds)))
            results = {}
            for s in taken:
                i = stds.index(s)
                difficulty = 1.6 - 0.1 * i
                if i == 1:
                    difficulty = -1.9  # weak everywhere
                if i == 2 and school.curriculum == "british":
                    difficulty -= 2.2  # weak in one curriculum only
                results[s] = sum(rng.random() < _sigmoid(ability + difficulty)
                                 for _ in range(ITEMS_PER_STANDARD))
            pupils.append(_Pupil(track, results))
        all_pupils.extend(pupils)
        school_roster += roster
        school_sat += sat
        for group_track in (None, "native", "additional"):
            group = [p for p in pupils if group_track is None or p.track == group_track]
            if not group:
                continue
            integ = _integrity(rng, sat) if group_track is None else None
            # A track's roster: its pupils who sat, scaled up by the school's participation.
            g_roster = roster if group_track is None else max(
                len(group), round(len(group) / school.participation))
            figures.append(_figure(grade, group_track, None, g_roster, len(group), group, integ))
            for s in stds:
                takers = [p for p in group if s in p.results]
                if takers:
                    figures.append(_figure(grade, group_track, s, g_roster, len(group), takers))
    school_integ: dict[str, int] = {}
    for f in figures:
        if f.track is None and f.standard_id is None:
            for k, v in f.integrity.items():
                school_integ[k] = school_integ.get(k, 0) + v
    figures.append(_figure(None, None, None, school_roster, school_sat, all_pupils,
                           school_integ))
    return SchoolInput(
        organisation_id=school.id, snapshot_id=None, region_id=region_id(school.region),
        curriculum_type=school.curriculum, school_type="private", voucher=school.voucher,
        profile_keys=(PROFILE_KEY,), locally_configured=(), figures=tuple(figures))


def period_inputs(seed: int, period_index: int, standards: Mapping[int, Sequence[uuid.UUID]]
                  ) -> list[SchoolInput]:
    return [school_input(seed, s, period_index, standards) for s in schools(seed)]
