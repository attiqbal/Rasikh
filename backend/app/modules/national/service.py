"""National and regional view service (WS10).

Who sees what:
- a nation's authority admins: every national, group and school figure of their nation;
- a region's authority admins: national figures (as a benchmark), their own region, and the
  schools in it when `national.region_school_list` is on; never another region;
- school leaders: a benchmark of national, same-curriculum and own-region figures;
- anyone: the synthetic demo, which holds no real school or pupil.
Nobody here sees a pupil, a class or a teacher. Not found is 404 for anything not visible.
"""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID, uuid5

from sqlalchemy import func, insert, select
from sqlalchemy.orm import Session

from app.modules.national import aggregate, gaps, synthetic
from app.modules.national.inputs import SchoolInput, snapshot_inputs
from app.modules.national.models import Cell, Release
from app.modules.national.ports import NationalDirectory, SettingsRecords
from app.modules.policy import loader
from app.modules.policy.resolve import resolve
from app.modules.policy.store import ScopeChain
from app.modules.standards.service import SqlStandardsService
from app.modules.standards.subjects import LOOP_SUBJECTS
from app.modules.tenancy.memberships import Role
from app.modules.tenancy.scopes import Level

DEMO_NATION = uuid5(synthetic.NAMESPACE, "nation:demo")
DEMO_FRAMEWORK = "qa-arabic-moehe-2018"
SYNTHETIC_BANNER = {
    "en": "Synthetic demo: fictional schools and generated results. Not real data.",
    "ar": "عرض تجريبي: مدارس متخيلة ونتائج مولّدة. ليست بيانات حقيقية.",
}
EQUATING_NOTE = {
    "en": "Periods are compared on raw shares. Check-in forms are not yet linked by calibrated "
          "anchor items, so a change can reflect a harder or easier form as well as learning.",
    "ar": "تُقارن الفترات بالنسب الخام. لم تُربط نماذج التحقق بعد ببنود مرجعية معايَرة، لذلك قد "
          "يعكس التغيّر صعوبة النموذج أو سهولته لا التعلّم وحده.",
}


class Forbidden(PermissionError):
    pass


class NotFound(LookupError):
    pass


class Refused(ValueError):
    pass


@dataclass(frozen=True)
class Access:
    """What a viewer may see of one release: everything, or national figures plus regions."""

    regions: frozenset[str] | None  # None: all; else region ids (str) visible

    def sees(self, breakdown: str, value: str, school_region: Mapping[str, str]) -> bool:
        if self.regions is None or breakdown in ("nation",):
            return True
        if breakdown == "region":
            return value in self.regions
        if breakdown == "school":
            return school_region.get(value) in self.regions
        return False  # other groupings span regions


ALL = Access(None)


def _cell_out(c: aggregate.Cell, labels: Mapping[str, Any]) -> dict[str, Any]:
    k = c.key
    names = {"region": labels.get("regions", {}), "school": labels.get("schools", {})}
    label = names.get(k.breakdown, {}).get(k.value)
    shown = c.suppressed is None
    return {
        "breakdown": k.breakdown, "value": k.value or None,
        "label": {"en": label["en"], "ar": label["ar"]} if label else None,
        "grade": k.grade or None, "track": k.track or None, "standard_id": k.standard or None,
        "hidden": c.suppressed,
        "schools": c.schools if shown else None, "pupils": c.pupils if shown else None,
        "roster": c.roster if shown else None, "sat": c.sat if shown else None,
        "participation": c.participation, "low_participation": c.low_participation,
        "mean": c.mean, "lower": c.lower, "upper": c.upper,
        "reaching": c.reaching, "reaching_lower": c.reaching_lower,
        "reaching_upper": c.reaching_upper, "integrity": c.integrity or None,
    }


def _to_rule_cell(c: Cell) -> aggregate.Cell:
    return aggregate.Cell(
        key=aggregate.Key(c.breakdown, c.value, c.grade, c.track, c.standard_key),
        schools=c.schools, roster=c.roster, sat=c.sat, pupils=c.pupils, mean=c.mean,
        lower=c.lower, upper=c.upper, reaching=c.reaching, reaching_lower=c.reaching_lower,
        reaching_upper=c.reaching_upper, participation=c.participation,
        low_participation=c.low_participation, integrity=dict(c.integrity or {}),
        suppressed=c.suppressed)


class NationalService:
    def __init__(self, db: Session, directory: NationalDirectory,
                 settings_store: SettingsRecords) -> None:
        self.db = db
        self.directory = directory
        self.settings_store = settings_store

    # ---- settings ----------------------------------------------------------------------------

    def _settings(self, nation_id: UUID) -> dict[str, Any]:
        loader.load()
        chain = ScopeChain(nation=nation_id)
        keys = ("national.min_pupils", "national.min_schools", "national.min_participation_pct",
                "national.weak_standard_reaching_pct", "national.gap_points",
                "national.region_school_list")
        return {k: resolve(k, self.settings_store.records(k, chain)).value for k in keys}

    @staticmethod
    def _rules(s: Mapping[str, Any]) -> aggregate.Rules:
        return aggregate.Rules(min_pupils=int(s["national.min_pupils"]),
                               min_schools=int(s["national.min_schools"]),
                               min_participation_pct=int(s["national.min_participation_pct"]),
                               school_list=bool(s["national.region_school_list"]))

    @staticmethod
    def _thresholds(s: Mapping[str, Any]) -> gaps.Thresholds:
        return gaps.Thresholds(weak_reaching=int(s["national.weak_standard_reaching_pct"]) / 100,
                               gap=int(s["national.gap_points"]) / 100)

    # ---- access ------------------------------------------------------------------------------

    def _access(self, actor_id: UUID | None, release: Release) -> Access:
        if release.data_kind == "synthetic":
            return ALL  # fictional data: the demo is open to anyone who can reach the API
        if actor_id is None:
            raise NotFound("release")
        ms = [m for m in self.directory.memberships_for(actor_id)
              if m.role is Role.AUTHORITY_ADMIN]
        if any(m.scope_level is Level.NATION and m.scope_id == release.nation_id for m in ms):
            return ALL
        regions = frozenset(str(m.scope_id) for m in ms if m.scope_level is Level.REGION
                            and str(m.scope_id) in release.labels.get("regions", {}))
        if regions:
            return Access(regions)
        raise NotFound("release")

    def _require_nation_admin(self, actor_id: UUID, nation_id: UUID) -> None:
        if not any(m.role is Role.AUTHORITY_ADMIN and m.scope_level is Level.NATION
                   and m.scope_id == nation_id
                   for m in self.directory.memberships_for(actor_id)):
            raise Forbidden("only the nation's authority admins take national releases")

    # ---- releases ----------------------------------------------------------------------------

    def _store(self, *, nation_id: UUID, client_key: str, data_kind: str, subject: str,
               period: Any, inputs: Sequence[SchoolInput], left_out: Mapping[str, int],
               labels: Mapping[str, Any], created_by: UUID | None, now: datetime,
               generator: str | None = None, seed: int | None = None) -> Release:
        settings = self._settings(nation_id)
        used, unusable, profile = aggregate.usable(inputs)
        cells = aggregate.pool(used, self._rules(settings))
        version = (self.db.scalar(select(func.max(Release.version)).where(
            Release.nation_id == nation_id, Release.data_kind == data_kind,
            Release.subject == subject, Release.school_year == period.school_year,
            Release.period_seq == period.seq)) or 0) + 1
        rel = Release(
            nation_id=nation_id, client_key=client_key, data_kind=data_kind, subject=subject,
            school_year=period.school_year, period_seq=period.seq,
            period_name_en=period.name_en, period_name_ar=period.name_ar, version=version,
            method_version=aggregate.METHOD_VERSION, profile_key=profile, settings=settings,
            schools_included=len(used),
            schools_left_out=dict(sorted({**left_out, **unusable}.items())),
            snapshot_ids=[str(s.snapshot_id) for s in used if s.snapshot_id],
            labels=dict(labels), generator=generator, seed=seed, created_by=created_by)
        rel.created_at = now
        self.db.add(rel)
        self.db.flush()
        rows = [{
            "release_id": rel.id, "breakdown": c.key.breakdown, "value": c.key.value,
            "grade": c.key.grade, "track": c.key.track, "standard_key": c.key.standard,
            "standard_id": UUID(c.key.standard) if c.key.standard else None,
            "schools": c.schools, "roster": c.roster, "sat": c.sat, "pupils": c.pupils,
            "mean": c.mean, "lower": c.lower, "upper": c.upper, "reaching": c.reaching,
            "reaching_lower": c.reaching_lower, "reaching_upper": c.reaching_upper,
            "participation": c.participation, "low_participation": c.low_participation,
            "integrity": c.integrity, "suppressed": c.suppressed} for c in cells]
        if rows:
            self.db.execute(insert(Cell), rows)
        self.db.flush()
        return rel

    def take_release(self, actor_id: UUID, nation_id: UUID, *, subject: str, school_year: int,
                     period_seq: int, client_key: str, now: datetime) -> Release:
        """Pool every school's latest reported snapshot for a period (real data)."""
        self._require_nation_admin(actor_id, nation_id)
        if subject not in LOOP_SUBJECTS:
            raise Refused(f"{subject}: not a Rasikh subject yet")
        found = self.db.scalar(select(Release).where(Release.nation_id == nation_id,
                                                     Release.client_key == client_key))
        if found:
            return found
        orgs = self.directory.schools_in(nation_id)
        inputs, left_out, period = snapshot_inputs(
            self.db, [o.id for o in orgs], subject=subject, school_year=school_year,
            period_seq=period_seq)
        if period is None:
            raise Refused("no school has a reported snapshot for this period yet")
        region_ids = {o.region_id for o in orgs if o.region_id}
        regions = self.directory.authority_names(region_ids)
        schools = self.directory.school_names(s.organisation_id for s in inputs)
        region_of = {o.id: o.region_id for o in orgs}
        labels = {"regions": {str(k): {"en": v.en, "ar": v.ar} for k, v in regions.items()},
                  "schools": {str(k): {"en": v.en, "ar": v.ar,
                                       **({"region": str(region_of[k])} if region_of.get(k)
                                          else {})}
                              for k, v in schools.items()}}
        return self._store(nation_id=nation_id, client_key=client_key, data_kind="real",
                           subject=subject, period=period, inputs=inputs, left_out=left_out,
                           labels=labels, created_by=actor_id, now=now)

    def demo_standards(self, per_grade: int = 8) -> dict[int, list[UUID]]:
        """Real standard codes for the demo's grades (the figures are generated, the standards
        are the official 2018 MoEHE Arabic standards)."""
        svc = SqlStandardsService(self.db)
        fw = svc.framework(DEMO_FRAMEWORK)
        if fw is None:
            raise Refused(f"import the {DEMO_FRAMEWORK} standards first")
        return {g: [s.id for s in sorted(svc.standards_for(fw.id, g), key=lambda s: s.code)
                    ][:per_grade] for g in synthetic.GRADES}

    def seed_demo(self, now: datetime, *, seed: int = 1,
                  standards: Mapping[int, Sequence[UUID]] | None = None) -> list[Release]:
        """Generate the synthetic demo: 48 fictional schools over three periods. Idempotent:
        the same seed returns the releases already made."""
        stds = standards or self.demo_standards()
        demo = synthetic.schools(seed)
        labels = synthetic.labels(demo)
        out = []
        for i, period in enumerate(synthetic.PERIODS):
            key = f"demo:{synthetic.GENERATOR_VERSION}:{seed}:{i}"
            found = self.db.scalar(select(Release).where(Release.nation_id == DEMO_NATION,
                                                         Release.client_key == key))
            if found:
                out.append(found)
                continue
            out.append(self._store(
                nation_id=DEMO_NATION, client_key=key, data_kind="synthetic", subject="arabic",
                period=period, inputs=synthetic.period_inputs(seed, i, stds), left_out={},
                labels=labels, created_by=None, now=now, generator=synthetic.GENERATOR_VERSION,
                seed=seed))
        return out

    def release(self, release_id: UUID) -> Release:
        rel = self.db.get(Release, release_id)
        if rel is None:
            raise NotFound("release")
        return rel

    def _header(self, rel: Release) -> dict[str, Any]:
        return {
            "id": str(rel.id), "data_kind": rel.data_kind,
            "synthetic": rel.data_kind == "synthetic",
            "banner": SYNTHETIC_BANNER if rel.data_kind == "synthetic" else None,
            "generator": rel.generator, "seed": rel.seed, "subject": rel.subject,
            "school_year": rel.school_year, "period_seq": rel.period_seq,
            "period": {"en": rel.period_name_en, "ar": rel.period_name_ar},
            "version": rel.version, "method_version": rel.method_version,
            "gaps_version": gaps.GAPS_VERSION, "profile_key": rel.profile_key,
            "settings": rel.settings, "schools_included": rel.schools_included,
            "schools_left_out": rel.schools_left_out, "equating": "none",
            "equating_note": EQUATING_NOTE, "created_at": rel.created_at.isoformat(),
        }

    def releases(self, actor_id: UUID | None, *, data_kind: str,
                 nation_id: UUID | None = None) -> list[dict[str, Any]]:
        stmt = select(Release).where(Release.data_kind == data_kind)
        if nation_id is not None:
            stmt = stmt.where(Release.nation_id == nation_id)
        out = []
        for rel in self.db.scalars(stmt.order_by(Release.school_year, Release.period_seq,
                                                 Release.version)):
            try:
                self._access(actor_id, rel)
            except NotFound:
                continue
            out.append(self._header(rel))
        return out

    def _history(self, rel: Release) -> list[Release]:
        """Latest version of each period of the same series, up to and including `rel`."""
        rows = self.db.scalars(select(Release).where(
            Release.nation_id == rel.nation_id, Release.data_kind == rel.data_kind,
            Release.subject == rel.subject).order_by(
            Release.school_year, Release.period_seq, Release.version)).all()
        latest: dict[tuple[int, int], Release] = {}
        for r in rows:
            if (r.school_year, r.period_seq) <= (rel.school_year, rel.period_seq):
                latest[(r.school_year, r.period_seq)] = r
        latest[(rel.school_year, rel.period_seq)] = rel
        return [latest[k] for k in sorted(latest)]

    def _cells(self, rel: Release, *, breakdowns: Iterable[str] | None = None,
               grade: int | None = None, standard: bool | None = None) -> list[Cell]:
        stmt = select(Cell).where(Cell.release_id == rel.id)
        if breakdowns is not None:
            stmt = stmt.where(Cell.breakdown.in_(tuple(breakdowns)))
        if grade is not None:
            stmt = stmt.where(Cell.grade == grade)
        if standard is False:
            stmt = stmt.where(Cell.standard_key == "")
        return list(self.db.scalars(stmt.order_by(Cell.breakdown, Cell.value, Cell.grade,
                                                  Cell.track, Cell.standard_key)))

    @staticmethod
    def _school_regions(rel: Release) -> dict[str, str]:
        """Each school's region, captured in the release's labels at release time."""
        return {sid: v["region"] for sid, v in rel.labels.get("schools", {}).items()
                if v.get("region")}

    def _standard_labels(self, ids: Iterable[str]) -> dict[str, dict[str, Any]]:
        found = SqlStandardsService(self.db).standards_by_id(UUID(i) for i in set(ids) if i)
        return {str(sid): {"code": s.code, "grade": s.grade, "title_ar": s.title_ar,
                           "title_en": s.title_en, "framework": f.code,
                           "provenance": f.provenance.value, "text_status": f.text_status}
                for sid, (s, f) in found.items()}

    def overview(self, actor_id: UUID | None, release_id: UUID, *, grade: int = 0
                 ) -> dict[str, Any]:
        """The national dashboard for one period: headline, breakdowns, standards, trend and
        ranked gaps. A region admin gets the same page cut to national figures and their own
        region."""
        rel = self.release(release_id)
        access = self._access(actor_id, rel)
        regions_of = self._school_regions(rel)
        history = self._history(rel)
        hist_cells = [[_to_rule_cell(c) for c in self._cells(h)] for h in history[-3:]]
        current = hist_cells[-1]
        visible = [c for c in current if access.sees(c.key.breakdown, c.key.value, regions_of)]

        def pick(pred: Any) -> list[dict[str, Any]]:
            return [_cell_out(c, rel.labels) for c in visible if pred(c.key)]

        std_ids = [c.key.standard for c in visible if c.key.standard]
        found = self._standard_labels(std_ids)
        gap_list = gaps.rank(visible, [[c for c in h if access.sees(
            c.key.breakdown, c.key.value, regions_of)] for h in hist_cells],
            self._thresholds(rel.settings))
        trend = []
        for h, cells in zip(history[-len(hist_cells):], hist_cells, strict=True):
            nat = next((c for c in cells if c.key == aggregate.Key("nation", "", grade, "", "")),
                       None)
            trend.append({"release_id": str(h.id),
                          "period": {"en": h.period_name_en, "ar": h.period_name_ar},
                          "figure": _cell_out(nat, rel.labels) if nat else None})
        for i in range(1, len(trend)):
            ch = gaps.change(
                next((c for c in hist_cells[i] if c.key == aggregate.Key(
                    "nation", "", grade, "", "")), None),
                next((c for c in hist_cells[i - 1] if c.key == aggregate.Key(
                    "nation", "", grade, "", "")), None))
            trend[i]["change"] = ch
            trend[i]["direction"] = gaps.direction(ch)
        return {
            "release": self._header(rel),
            "scope": "nation" if access.regions is None else "region",
            "regions_visible": sorted(access.regions) if access.regions is not None else None,
            "grade": grade or None,
            "grades": sorted({c.key.grade for c in current if c.key.grade}),
            "headline": pick(lambda k: k.breakdown == "nation" and not k.track
                             and not k.standard),
            # By track; with all grades, each grade's split (a school sends tracks per grade).
            "tracks": pick(lambda k: k.breakdown == "nation" and k.track and not k.standard
                           and (k.grade == grade or (grade == 0 and k.grade > 0))),
            "breakdowns": {b: pick(lambda k, b=b: k.breakdown == b and k.grade == grade
                                   and not k.track and not k.standard)
                           for b in aggregate.GROUP_BREAKDOWNS},
            "standards": sorted((
                {**_cell_out(c, rel.labels), "standard": found.get(c.key.standard)}
                for c in visible if c.key.breakdown == "nation" and c.key.standard
                and not c.key.track and (grade == 0 or c.key.grade == grade)),
                key=lambda s: (s["grade"] or 0, (s["standard"] or {}).get("code", ""))),
            "trend": trend,
            "gaps": [{**g, "standard": found.get(g["where"]["standard_id"] or ""),
                      "label": rel.labels.get("regions", {}).get(g["where"]["value"] or "")}
                     for g in gap_list],
            "levers": gaps.levers(),
            "labels": {"regions": rel.labels.get("regions", {})},
        }

    def region_view(self, actor_id: UUID | None, release_id: UUID, region_id: UUID, *,
                    grade: int = 0) -> dict[str, Any]:
        """One region for its supervisors: the region against the nation, standards weak across
        the area, and the schools in it by name (never ranked) when the setting allows."""
        rel = self.release(release_id)
        access = self._access(actor_id, rel)
        rid = str(region_id)
        if rid not in rel.labels.get("regions", {}) or not access.sees("region", rid, {}):
            raise NotFound("region")
        regions_of = self._school_regions(rel)
        history = self._history(rel)
        prev = history[-2] if len(history) >= 2 else None
        cells = [_to_rule_cell(c) for c in self._cells(rel)]
        prev_cells = ({c.key: c for c in (_to_rule_cell(x) for x in self._cells(prev))}
                      if prev else {})
        region = [c for c in cells if c.key.breakdown == "region" and c.key.value == rid]
        nation = {c.key: c for c in cells if c.key.breakdown == "nation"}
        std_ids = [c.key.standard for c in region if c.key.standard]
        found = self._standard_labels(std_ids)
        t = self._thresholds(rel.settings)
        standards = []
        for c in region:
            k = c.key
            if not k.standard or k.track or (grade and k.grade != grade):
                continue
            n = nation.get(aggregate.Key("nation", "", k.grade, "", k.standard))
            standards.append({**_cell_out(c, rel.labels), "standard": found.get(k.standard),
                              "nation": _cell_out(n, rel.labels) if n else None,
                              "weak": c.suppressed is None and c.reaching is not None
                              and c.reaching < t.weak_reaching})
        standards.sort(key=lambda s: (s["grade"] or 0, (s["standard"] or {}).get("code", "")))
        schools: list[dict[str, Any]] | None = None
        if rel.settings.get("national.region_school_list"):
            schools = []
            for c in cells:
                k = c.key
                if k.breakdown != "school" or regions_of.get(k.value) != rid \
                        or k.grade != grade or k.track or k.standard:
                    continue
                ch = gaps.change(c, prev_cells.get(k))
                schools.append({**_cell_out(c, rel.labels), "change": ch,
                                "direction": gaps.direction(ch)})
            # Name order, never ranked (design: "monitoring, not automatic rating").
            schools.sort(key=lambda s: ((s["label"] or {}).get("en") or "", s["value"]))
        here = aggregate.Key("region", rid, grade, "", "")
        now_c = next((c for c in region if c.key == here), None)
        ch = gaps.change(now_c, prev_cells.get(here))
        return {
            "release": self._header(rel),
            "region": {"id": rid, "label": rel.labels["regions"][rid]},
            "grade": grade or None,
            "figure": _cell_out(now_c, rel.labels) if now_c else None,
            "nation": _cell_out(nation[aggregate.Key("nation", "", grade, "", "")], rel.labels)
            if aggregate.Key("nation", "", grade, "", "") in nation else None,
            "change": ch, "direction": gaps.direction(ch),
            "tracks": [_cell_out(c, rel.labels) for c in region
                       if c.key.grade == grade and c.key.track and not c.key.standard],
            "grades": [_cell_out(c, rel.labels) for c in region
                       if c.key.grade and not c.key.track and not c.key.standard],
            "standards": standards,
            "schools": schools,
            "levers": [lv for lv in gaps.levers()
                       if {"flat_region", "falling_region", "region_gap"} & set(lv["applies_to"])],
        }

    def school_benchmark(self, actor_id: UUID, organisation_id: UUID, *, subject: str,
                         school_year: int, period_seq: int) -> dict[str, Any]:
        """For a school's leaders: national, same-curriculum and own-region figures for the
        period (design: "a fair benchmark ... which no school can get today")."""
        if not any(m.organisation_id == organisation_id
                   and m.role in (Role.SCHOOL_LEADER, Role.SCHOOL_ADMIN)
                   for m in self.directory.memberships_for(actor_id)):
            raise NotFound("school")
        org = self.directory.organisation(organisation_id)
        nation_id = self.directory.nation_of(organisation_id)
        if org is None or nation_id is None:
            raise NotFound("school")
        rel = self.db.scalar(select(Release).where(
            Release.nation_id == nation_id, Release.data_kind == "real",
            Release.subject == subject, Release.school_year == school_year,
            Release.period_seq == period_seq).order_by(Release.version.desc()).limit(1))
        if rel is None:
            raise NotFound("release")
        wanted = {("nation", ""), ("curriculum", org.curriculum_type or "")}
        if org.region_id:
            wanted.add(("region", str(org.region_id)))
        cells = [c for c in self._cells(rel, breakdowns=("nation", "curriculum", "region"),
                                        standard=False)
                 if (c.breakdown, c.value) in wanted and not c.track]
        return {"release": self._header(rel),
                "figures": [_cell_out(_to_rule_cell(c), rel.labels) for c in cells]}
