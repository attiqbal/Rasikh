"""WS10 national view against the database: real releases from WS5 snapshot cells, the synthetic
demo, who sees what, and the HTTP API.

Done when (plan): a period's national release pools only national-scope aggregates from reported
snapshots, hides small groups, never mixes generated and real data, a region supervisor sees only
their region, and the demo opens without signing in and says it is synthetic everywhere.
"""

import uuid
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.main import app
from app.modules.identity.models import User
from app.modules.national import api, synthetic
from app.modules.national.models import Cell, Release
from app.modules.national.ports import DefaultSettings, Names
from app.modules.national.service import DEMO_NATION, Forbidden, NationalService, NotFound, Refused
from app.modules.policy.resolve import SettingRecord
from app.modules.policy.store import ScopeChain
from app.modules.reports.models import Snapshot, SnapshotCell
from app.modules.schools import models as sm
from app.modules.schools.service import Organisation, SchoolType
from app.modules.standards.importer import import_data
from app.modules.standards.service import SqlStandardsService
from app.modules.tenancy.memberships import Membership, Role
from app.modules.tenancy.scopes import Level

NOW = datetime(2027, 1, 25, 8, 0, tzinfo=UTC)
NATION, NORTH, SOUTH = (uuid.uuid4() for _ in range(3))


def _framework() -> dict[str, Any]:
    return {
        "provenance": "official",
        "source": {"publisher": "Test", "year": 2026, "url": "https://example.test"},
        "framework": {"code": "test-national", "subject": "arabic", "title_ar": "إطار",
                      "title_en": "Test framework", "version": "0", "track": "native"},
        "domains": [{"code": "reading", "name_ar": "القراءة", "name_en": "Reading"}],
        "strands": [{"band": "4-6", "number": 1, "domain": "reading", "name_ar": "محور",
                     "name_en": "Strand"}],
        "competencies": [],
        "standards": [{"code": f"TN.G0{g}.01.0{i}", "grade": g, "band": "4-6", "strand": 1,
                       "number": i, "text_ar": f"نص {g} {i}", "competencies": [],
                       "outcomes": []} for g in (4, 5, 6) for i in range(1, 9)],
        "prerequisites": [],
    }


@dataclass
class FakeDirectory:
    memberships: dict[uuid.UUID, list[Membership]] = field(default_factory=dict)
    orgs: dict[uuid.UUID, Organisation] = field(default_factory=dict)

    def memberships_for(self, person_id: uuid.UUID) -> Sequence[Membership]:
        return self.memberships.get(person_id, [])

    def schools_in(self, nation_id: uuid.UUID) -> Sequence[Organisation]:
        return list(self.orgs.values()) if nation_id == NATION else []

    def organisation(self, organisation_id: uuid.UUID) -> Organisation | None:
        return self.orgs.get(organisation_id)

    def nation_of(self, organisation_id: uuid.UUID) -> uuid.UUID | None:
        return NATION if organisation_id in self.orgs else None

    def authority_names(self, ids: Iterable[uuid.UUID]) -> dict[uuid.UUID, Names]:
        names = {NORTH: Names("North", "الشمال"), SOUTH: Names("South", "الجنوب")}
        return {i: names[i] for i in ids if i in names}

    def school_names(self, ids: Iterable[uuid.UUID]) -> dict[uuid.UUID, Names]:
        return {i: Names(self.orgs[i].name, f"مدرسة {self.orgs[i].name[-1]}") for i in ids}


@dataclass
class Store:
    values: dict[str, object] = field(default_factory=dict)

    def records(self, key: str, chain: ScopeChain) -> Sequence[SettingRecord]:
        if key in self.values and chain.nation:
            return [SettingRecord(Level.NATION, chain.nation, value=self.values[key])]  # type: ignore[arg-type]
        return []


def _user(db: Session, tag: str) -> uuid.UUID:
    u = User(email=f"nat-{uuid.uuid4().hex[:8]}-{tag}@example.test", role="student")
    db.add(u)
    db.flush()
    return u.id


@dataclass
class World:
    svc: NationalService
    dirs: FakeDirectory
    store: Store
    nation_admin: uuid.UUID
    north_admin: uuid.UUID
    leader: uuid.UUID
    schools: list[uuid.UUID]
    standards: dict[int, list[uuid.UUID]]


def _snapshot(db: Session, org: Organisation, by: uuid.UUID, std: uuid.UUID, *, mean: float,
              pupils: int, below: int, evidence: str = "reported",
              local: Sequence[str] = ()) -> Snapshot:
    snap = Snapshot(
        organisation_id=org.id, client_key=uuid.uuid4().hex, subject="arabic", school_year=2026,
        period_seq=1, period_name_en="Semester 1", period_name_ar="الفصل الأول",
        starts_on=date(2026, 9, 1), ends_on=date(2027, 1, 22), version=1, evidence=evidence,
        method_version="snapshot-v1", settings={}, settings_fingerprint="x" * 16,
        locally_configured=list(local), profile_keys=["official-8-v1"],
        school={"region_id": str(org.region_id) if org.region_id else None,
                "curriculum_type": org.curriculum_type, "school_type": "private",
                "voucher": org.voucher},
        integrity={}, created_by=by)
    db.add(snap)
    db.flush()

    def cell(level: str, scope: str, grade: int | None, track: str | None,
             standard: uuid.UUID | None, n: int, m: float, b: int,
             klass: uuid.UUID | None = None) -> None:
        db.add(SnapshotCell(
            snapshot_id=snap.id, organisation_id=org.id, level=level, tier_scope=scope,
            grade=grade, class_id=klass, track=track, standard_id=standard, roster=n + 2, sat=n,
            pupils_with_result=n, answers=n * 4, correct=int(n * 4 * m), mean_share=m,
            lower=m - 0.05, upper=m + 0.05, below_minimum=b, below_lower=None,
            below_upper=None, bands={}, small_group=n < 5,
            integrity={"flagged_sittings": 1, "excluded_by_school": {"ill": 1}}
            if level == "school" else {}))

    cell("school", "national", None, None, None, pupils, mean, below)
    cell("grade", "national", 5, None, None, pupils, mean, below)
    cell("grade", "national", 5, None, std, pupils, mean, below)
    # Never read: reported-only results, and class cells (nobody above a school sees a class).
    cell("school", "reported", None, None, None, 999, 0.99, 0)
    klass = sm.SchoolClass(organisation_id=org.id, name="5A", grade=5, academic_year="2026-2027")
    db.add(klass)
    db.flush()
    cell("class", "national", 5, None, None, pupils, mean, below, klass=klass.id)
    db.flush()
    return snap


@pytest.fixture
def world(session: Session) -> World:
    import_data(session, _framework(), "test-national-hash")
    svc_std = SqlStandardsService(session)
    fw = svc_std.framework("test-national")
    assert fw is not None
    standards = {g: [s.id for s in svc_std.standards_for(fw.id, g)] for g in (4, 5, 6)}
    nation_admin, north_admin, leader, taker = (_user(session, t) for t in
                                                ("nation", "north", "leader", "taker"))
    dirs = FakeDirectory()
    orgs = []
    for i in range(7):
        region = NORTH if i < 4 else SOUTH
        org = Organisation(uuid.uuid4(), f"School {i}", region, "british" if i % 2 else "ib",
                           SchoolType.PRIVATE, i % 3 == 0)
        dirs.orgs[org.id] = org
        orgs.append(org)
    # WS5 snapshots carry foreign keys to WS3's organisations, so the schools exist in the
    # database too (the service itself still reads them through FakeDirectory).
    session.add(sm.Authority(id=NATION, level=1, kind="nation", name="Nation"))
    session.flush()
    session.add_all([sm.Authority(id=r, level=2, kind="region", name=n, parent_id=NATION)
                     for r, n in ((NORTH, "North"), (SOUTH, "South"))])
    session.flush()
    session.add_all([sm.Organisation(id=o.id, name=o.name, nation_id=NATION, region_id=o.region_id,
                                     curriculum_type=o.curriculum_type, voucher=o.voucher,
                                     controller_name=o.name) for o in orgs])
    session.flush()
    for i, org in enumerate(orgs[:6]):
        _snapshot(session, org, taker, standards[5][0], mean=0.5 + i * 0.05, pupils=20,
                  below=6 - i)
    # One school changed national measurement locally, and the seventh only took a preview.
    _snapshot(session, orgs[6], taker, standards[5][0], mean=0.95, pupils=20, below=0,
              evidence="placeholder_preview")
    dirs.memberships = {
        nation_admin: [Membership(nation_admin, NATION, Role.AUTHORITY_ADMIN, Level.NATION,
                                  NATION)],
        north_admin: [Membership(north_admin, NORTH, Role.AUTHORITY_ADMIN, Level.REGION,
                                 NORTH)],
        leader: [Membership(leader, orgs[0].id, Role.SCHOOL_LEADER, Level.SCHOOL, orgs[0].id)],
    }
    store = Store()
    return World(NationalService(session, dirs, store), dirs, store, nation_admin,
                 north_admin, leader, [o.id for o in orgs], standards)


def _take(w: World, key: str = "release-key-1") -> Release:
    return w.svc.take_release(w.nation_admin, NATION, subject="arabic", school_year=2026,
                              period_seq=1, client_key=key, now=NOW)


def test_a_real_release_pools_national_aggregates_only(world: World, session: Session) -> None:
    rel = _take(world)
    assert rel.data_kind == "real" and rel.generator is None and rel.created_by is not None
    assert rel.schools_included == 6
    assert rel.schools_left_out == {"no_reported_snapshot": 1}
    assert len(rel.snapshot_ids) == 6
    nation = session.scalar(select(Cell).where(
        Cell.release_id == rel.id, Cell.breakdown == "nation", Cell.grade == 0,
        Cell.track == "", Cell.standard_key == ""))
    assert nation is not None
    assert nation.pupils == 120  # the reported-only 999-pupil cells were never read
    assert nation.mean == pytest.approx(sum(0.5 + i * 0.05 for i in range(6)) / 6)
    assert nation.reaching == pytest.approx(1 - sum(6 - i for i in range(6)) / 120)
    assert nation.integrity == {"excluded_by_school": 6, "flagged_sittings": 6,
                                "left_class": 0, "not_finished": 0,
                                "rapid_guesses_not_scored": 0, "retakes": 0,
                                "unsupervised_sittings": 0}
    assert _take(world).id == rel.id  # idempotent on client_key (invariant 6)


def test_each_subject_has_its_own_national_figures(world: World) -> None:
    _take(world)
    with pytest.raises(Refused, match="no school has"):  # no school closed maths
        world.svc.take_release(world.nation_admin, NATION, subject="maths", school_year=2026,
                               period_seq=1, client_key="release-maths", now=NOW)
    with pytest.raises(Refused, match="not a Rasikh subject"):
        world.svc.take_release(world.nation_admin, NATION, subject="ai", school_year=2026,
                               period_seq=1, client_key="release-ai", now=NOW)


def test_small_regions_are_hidden_with_no_numbers(world: World, session: Session) -> None:
    rel = _take(world)
    south = session.scalar(select(Cell).where(
        Cell.release_id == rel.id, Cell.breakdown == "region", Cell.value == str(SOUTH),
        Cell.grade == 0, Cell.standard_key == ""))
    assert south is not None and south.suppressed == "schools"  # two schools in the South
    assert (south.pupils, south.mean, south.reaching) == (0, None, None)


def test_only_the_nations_authority_takes_a_release(world: World) -> None:
    for who in (world.north_admin, world.leader):
        with pytest.raises(Forbidden):
            world.svc.take_release(who, NATION, subject="arabic", school_year=2026,
                                   period_seq=1, client_key="other-key-1", now=NOW)


def test_a_locally_configured_school_is_left_out(world: World, session: Session) -> None:
    org = world.dirs.orgs[world.schools[0]]
    session.execute(Snapshot.__table__.update().where(Snapshot.organisation_id == org.id)
                    .values(locally_configured=["loop.band_profile"]))
    rel = _take(world)
    assert rel.schools_included == 5
    assert rel.schools_left_out["locally_configured"] == 1


def test_region_supervisors_see_their_region_and_the_nation_only(world: World) -> None:
    rel = _take(world)
    view = world.svc.overview(world.north_admin, rel.id)
    assert view["scope"] == "region" and view["regions_visible"] == [str(NORTH)]
    assert view["breakdowns"]["curriculum"] == []
    assert all(c["value"] == str(NORTH) for c in view["breakdowns"]["region"])
    region = world.svc.region_view(world.north_admin, rel.id, NORTH)
    schools = region["schools"]
    assert schools is not None and len(schools) == 4
    labels = [s["label"]["en"] for s in schools]
    assert labels == sorted(labels)  # name order, never ranked
    with pytest.raises(NotFound):
        world.svc.region_view(world.north_admin, rel.id, SOUTH)
    with pytest.raises(NotFound):
        world.svc.overview(world.leader, rel.id)
    with pytest.raises(NotFound):
        world.svc.overview(None, rel.id)


def test_the_school_list_setting_hides_schools_from_regions(world: World) -> None:
    world.store.values["national.region_school_list"] = False
    rel = _take(world)
    assert world.svc.region_view(world.nation_admin, rel.id, NORTH)["schools"] is None


def test_the_nation_raises_the_minimum_and_more_is_hidden(world: World, session: Session
                                                          ) -> None:
    world.store.values["national.min_pupils"] = 25
    rel = _take(world)
    assert rel.settings["national.min_pupils"] == 25
    hidden = session.scalar(select(func.count()).select_from(Cell).where(
        Cell.release_id == rel.id, Cell.breakdown == "school", Cell.grade == 0,
        Cell.suppressed.is_not(None)))
    assert hidden == 6  # every school has 20 pupils


def test_school_leaders_get_a_benchmark(world: World) -> None:
    _take(world)
    out = world.svc.school_benchmark(world.leader, world.schools[0], subject="arabic",
                                     school_year=2026, period_seq=1)
    assert {(f["breakdown"], f["value"]) for f in out["figures"]} >= {("nation", None),
                                                                      ("region", str(NORTH))}
    with pytest.raises(NotFound):
        world.svc.school_benchmark(world.north_admin, world.schools[0], subject="arabic",
                                   school_year=2026, period_seq=1)


def test_the_demo_is_synthetic_idempotent_and_never_mixes_with_real_data(
        world: World, session: Session) -> None:
    _take(world)
    demo = world.svc.seed_demo(NOW, standards=world.standards)
    assert len(demo) == len(synthetic.PERIODS)
    assert all(r.data_kind == "synthetic" and r.generator == synthetic.GENERATOR_VERSION
               and r.nation_id == DEMO_NATION and r.created_by is None and not r.snapshot_ids
               for r in demo)
    again = world.svc.seed_demo(NOW, standards=world.standards)
    assert [r.id for r in again] == [r.id for r in demo]
    assert [r["data_kind"] for r in world.svc.releases(world.nation_admin, data_kind="real")] \
        == ["real"]
    view = world.svc.overview(None, demo[-1].id)
    assert view["release"]["synthetic"] and view["release"]["banner"]["ar"]
    assert view["release"]["equating"] == "none"
    assert view["gaps"] and all(g["where"]["breakdown"] != "school" for g in view["gaps"])
    assert len(view["trend"]) == 3 and view["trend"][-1]["direction"] is not None
    assert view["standards"] and view["standards"][0]["standard"]["code"].startswith("TN.")
    region = synthetic.region_id("doha")
    rv = world.svc.region_view(None, demo[-1].id, region)
    assert rv["schools"] and all(s["label"]["en"].startswith("Demo school")
                                 for s in rv["schools"])


@pytest.fixture
def demo_client(client: TestClient, world: World) -> TestClient:
    app.dependency_overrides[api.get_national_directory] = lambda: world.dirs
    app.dependency_overrides[api.get_national_settings] = DefaultSettings
    return client


def test_the_demo_api_opens_without_signing_in_and_serves_synthetic_only(
        demo_client: TestClient, world: World) -> None:
    real = _take(world)
    demo = world.svc.seed_demo(NOW, standards=world.standards)
    listed = demo_client.get("/api/v1/national/demo/releases").json()["releases"]
    assert {r["id"] for r in listed} == {str(r.id) for r in demo}
    r = demo_client.get(f"/api/v1/national/demo/releases/{demo[-1].id}?grade=5")
    assert r.status_code == 200 and r.json()["release"]["synthetic"] is True
    assert r.json()["grade"] == 5
    region = synthetic.region_id("al_rayyan")
    assert demo_client.get(
        f"/api/v1/national/demo/releases/{demo[-1].id}/regions/{region}").status_code == 200
    assert demo_client.get(f"/api/v1/national/demo/releases/{real.id}").status_code == 404
    assert demo_client.get(f"/api/v1/national/releases/{real.id}").status_code == 401
    assert demo_client.get("/api/v1/national/levers").json()["levers"]
