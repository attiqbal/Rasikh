# ruff: noqa: F811  (the `world` fixture is imported from the WS9 tests)
"""B5 families and messages against the database, on the WS9 test world (real WS3 schools,
classes, generated pupils, a linked parent and setting storage; WS4 practice; WS2 placeholder
standards), with B0's contract fakes for safeguarding, files and AI access.

Done when: notifications honour quiet hours, digests and urgency, once each; notices reach the
right families and record who read them; parent-teacher messages are logged, held through quiet
hours, screened for concerns and visible to leaders only with a record; the weekly message is
drafted from the week's learning, never sent unapproved, reaches parents and is counted; the
portfolio needs consent for media, keeps families to their own child, and erases with files.
"""

import json
import uuid
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

import tests.test_learner_profile_service as base
from app.modules.comms import models as cm
from app.modules.comms.family import family_week
from app.modules.comms.notifier import NotifyRefused, SqlNotifier
from app.modules.comms.ports import LoopWeeklyFacts, SchoolsCommsDirectory
from app.modules.comms.service import CommsService, Forbidden, NotFound, Refused
from app.modules.contracts import notify, privacy, testing
from app.modules.contracts.notify import Urgency
from app.modules.contracts.safeguarding import FlagReason, FlagSource
from app.modules.identity.models import User
from app.modules.portfolio import models as pm
from app.modules.portfolio import service as ps
from app.modules.standards.service import SqlStandardsService
from app.modules.tenancy.memberships import Role
from app.modules.tenancy.scopes import Level
from tests.test_b5_rules import _Echo
from tests.test_learner_profile_service import World, _set, world  # noqa: F401

NOW = datetime(2026, 9, 7, 7, 0, tzinfo=UTC)  # Monday 10:00 in Doha
EVENING = datetime(2026, 9, 7, 18, 0, tzinfo=UTC)  # Monday 21:00 in Doha
THURSDAY = datetime(2026, 9, 10, 7, 0, tzinfo=UTC)  # send day, 10:00 in Doha


@pytest.fixture
def fakes() -> Iterator[tuple[list[testing.RaisedFlag], testing.FakeFileStore]]:
    with testing.fake_safeguarding() as flags, testing.fake_file_store() as store, \
            testing.fake_access_log():
        yield flags, store


def _comms(w: World, db: Session, provider: object | None = None) -> CommsService:
    return CommsService(db, SchoolsCommsDirectory(w.schools), w.schools.store,
                        LoopWeeklyFacts(w.loop, SqlStandardsService(db)),
                        provider)  # type: ignore[arg-type]


def _portfolio(w: World, db: Session) -> ps.PortfolioService:
    return ps.PortfolioService(db, SchoolsCommsDirectory(w.schools), w.schools.store)


def _notifier(w: World, db: Session, at: datetime) -> SqlNotifier:
    return SqlNotifier(db, settings_store=w.schools.store, clock=lambda: at)


def _pupil_user(w: World, db: Session, pupil: uuid.UUID) -> uuid.UUID:
    from app.modules.schools.models import Pupil
    row = db.get(Pupil, pupil)
    assert row is not None
    return row.user_id


def _new_parent(w: World, db: Session, pupil: uuid.UUID) -> uuid.UUID:
    u = User(email=f"b5-{uuid.uuid4().hex[:8]}@family.example.com", role="guardian",
             status="active")
    db.add(u)
    db.flush()
    admin = db.get(User, w.admin)
    assert admin is not None
    w.schools.link_parent(w.schools.actor(admin), base.SCHOOL, u.email, pupil)
    return u.id


def _practise(w: World, pupil: uuid.UUID, sid: uuid.UUID, at: datetime) -> None:
    pa = w.loop.assign_practice(w.teacher, base.CLASS, [sid], opens_at=at - timedelta(hours=1),
                                closes_at=at + timedelta(days=3),
                                client_key=f"b5p-{sid.hex[:10]}-{at:%d%H}",
                                now=at - timedelta(hours=1))
    s = w.loop.start(pupil, pa.id, at, client_key=f"b5s-{pupil.hex[:8]}-{at:%d%H}")
    for i, it in enumerate(s.items):
        w.loop.answer(pupil, s.id, uuid.UUID(it["q"]), "A", revision=1,
                      now=at + timedelta(minutes=1 + i), time_ms=30_000)
    w.loop.submit(pupil, s.id, at + timedelta(minutes=15))


# ---- the notifier (contracts.notify) --------------------------------------------------------

def test_the_notifier_is_bound_and_honours_quiet_hours_digests_and_urgency(
        world: World, session: Session) -> None:
    w = world
    import app.modules.comms  # noqa: F401  (binding happens at import)
    assert notify.NOTIFIER.get() is SqlNotifier
    n = _notifier(w, session, NOW)
    # Timely in school hours: delivered now.
    r = n.send(w.parent, "b3.assignment_set", {"assignment_id": "a1"}, Urgency.TIMELY,
               dedupe_key="k1")
    assert r.id is not None and r.deliver_after is None and not r.duplicate
    assert n.send(w.parent, "b3.assignment_set", {"assignment_id": "a1"}, Urgency.TIMELY,
                  dedupe_key="k1").duplicate  # once only (invariant 6)
    assert n.unread(w.parent) == 1
    # Evening: held until 07:00 Doha; urgent goes only for closures and safety.
    e = _notifier(w, session, EVENING)
    held = e.send(w.parent, "b3.reminder", {"x": 1}, Urgency.URGENT, dedupe_key="k2")
    assert held.deliver_after is not None and held.deliver_after.astimezone(UTC).hour == 4
    now_ = e.send(w.parent, "closure.school_closed", {"day": "2026-09-08"}, Urgency.URGENT,
                  dedupe_key="k3")
    assert now_.deliver_after is None
    # Routine for a parent: into tomorrow's digest, delivered by the run as one digest.
    d1 = e.send(w.parent, "b2.lesson_published", {"lesson": "l1"}, dedupe_key="k4")
    d2 = e.send(w.parent, "b2.lesson_published", {"lesson": "l2"}, dedupe_key="k5")
    assert d1.digested and d2.digested and d1.deliver_after == d2.deliver_after
    assert d1.deliver_after is not None
    later = _notifier(w, session, d1.deliver_after + timedelta(minutes=1))
    out = later.deliver_due()
    assert out["delivered"] == 3 and out["digests"] == 1  # the held one and the two digested
    assert later.deliver_due() == {"delivered": 0, "digests": 0}  # safe to run again
    # Pupils' quiet hours are WS0's, and a person outside the school is refused.
    pupil_user = _pupil_user(w, session, w.pupils[1])
    assert e.send(pupil_user, "b3.reminder", {"x": 2}, Urgency.TIMELY,
                  dedupe_key="k6").deliver_after is not None
    with pytest.raises(NotifyRefused):
        n.send(w.outsider, "b3.reminder", {"x": 3}, organisation_id=base.SCHOOL)
    with pytest.raises(NotifyRefused):  # message text never goes into a notification
        n.send(w.parent, "b5.message", {"body": "x" * 500})
    _set(w, "comms.routine_digest", Level.SCHOOL, base.SCHOOL, "off")
    assert not e.send(w.parent, "b2.lesson_published", {"lesson": "l3"},
                      dedupe_key="k7").digested


# ---- notices --------------------------------------------------------------------------------

def test_notices_reach_families_and_record_reads(world: World, session: Session) -> None:
    w, svc = world, _comms(world, session)
    with pytest.raises(Forbidden):  # teachers post to their classes, not the whole school
        svc.publish_notice(w.teacher, base.SCHOOL, class_id=None, audience="families",
                           title_ar="رحلة", body_ar="رحلة إلى المتحف", title_en=None,
                           body_en=None, needs_ack=False, urgent=False, client_key="n0",
                           now=NOW)
    with pytest.raises(Refused):
        svc.publish_notice(w.teacher, base.SCHOOL, class_id=base.CLASS, audience="families",
                           title_ar="رحلة", body_ar=None, title_en=None, body_en=None,
                           needs_ack=False, urgent=False, client_key="n1", now=NOW)
    n = svc.publish_notice(w.teacher, base.SCHOOL, class_id=base.CLASS, audience="families",
                           title_ar="رحلة إلى المتحف", body_ar="نزور المتحف يوم الخميس.",
                           title_en="Museum trip", body_en="We visit the museum on Thursday.",
                           needs_ack=True, urgent=False, client_key="n2", now=NOW)
    assert svc.publish_notice(w.teacher, base.SCHOOL, class_id=base.CLASS, audience="families",
                              title_ar="x", body_ar="x", title_en=None, body_en=None,
                              needs_ack=False, urgent=False, client_key="n2",
                              now=NOW).id == n.id
    child = w.pupils[0]
    seen = svc.notices_for_parent(w.parent, child, NOW)
    assert [x["id"] for x in seen] == [str(n.id)] and not seen[0]["read"]
    with pytest.raises(NotFound):
        svc.notices_for_parent(w.parent, w.pupils[1], NOW)  # not their child
    svc.open_notice(w.parent, n.id, acknowledge=True, now=NOW, pupil_id=child)
    reach = svc.notice_reach(w.teacher, n.id)
    assert reach == {"notice_id": str(n.id), "parents_expected": 1, "read": 1,
                     "acknowledged": 1}
    # Pupils of the class see family notices; the outsider school sees nothing.
    assert svc.notices_for_pupil(child, _pupil_user(w, session, child), NOW)
    with pytest.raises(NotFound):
        svc.notice_reach(w.outsider, n.id)
    # Urgent notices are for leaders and go through quiet hours as safety notices.
    urgent = svc.publish_notice(w.admin, base.SCHOOL, class_id=None, audience="parents",
                                title_ar=None, body_ar=None, title_en="School closed",
                                body_en="The school is closed tomorrow.", needs_ack=False,
                                urgent=True, client_key="n3", now=EVENING)
    got = session.scalars(select(cm.Notification).where(
        cm.Notification.dedupe_key == f"b5.notice:{urgent.id}")).all()
    assert got and all(g.status == "delivered" and g.urgency == "urgent" for g in got)
    svc.withdraw_notice(w.teacher, n.id, NOW)
    assert svc.notices_for_parent(w.parent, child, EVENING)[0]["id"] == str(urgent.id)


# ---- logged parent-teacher threads ----------------------------------------------------------

def test_threads_are_logged_held_through_quiet_hours_and_screened(
        world: World, session: Session, fakes: tuple[list[testing.RaisedFlag],
                                                     testing.FakeFileStore]) -> None:
    w, svc = world, _comms(world, session)
    flags, _ = fakes
    child = w.pupils[0]
    assert svc.contacts(w.parent, child) == [w.teacher]
    with pytest.raises(NotFound):  # a parent cannot write about another child
        svc.start_thread(w.parent, w.pupils[1], other_id=w.teacher, topic="Reading",
                         body="Hello", client_key="t0", now=NOW)
    with pytest.raises(NotFound):  # nor to someone who does not teach their child
        svc.start_thread(w.parent, child, other_id=w.outsider, topic="Reading",
                         body="Hello", client_key="t0", now=NOW)
    # An evening message is stored at once and reaches the teacher at 07:00.
    t = svc.start_thread(w.parent, child, other_id=w.teacher, topic="Reading at home",
                         body="How can we help with reading?", client_key="t1", now=EVENING)
    assert svc.start_thread(w.parent, child, other_id=w.teacher, topic="x", body="x",
                            client_key="t1", now=EVENING).id == t.id
    view = svc.open_thread(w.teacher, t.id, EVENING)
    assert view["messages"] == []  # not delivered yet
    morning = EVENING + timedelta(hours=11)
    view = svc.open_thread(w.teacher, t.id, morning)
    assert [m["body"] for m in view["messages"]] == ["How can we help with reading?"]
    assert view["reply_within_school_days"] == 2
    reply = svc.send_message(w.teacher, t.id, "Read together for ten minutes each night.",
                             client_key="r1", now=morning)
    assert reply.deliver_at == morning
    # Concern words go to the welfare queue by reference, never by text.
    worry = svc.send_message(w.parent, t.id, "I'm worried he is being bullied at break.",
                             client_key="r2", now=morning)
    assert worry.concern_flag == "bullying"
    assert flags[-1].source is FlagSource.MESSAGE and flags[-1].reason is FlagReason.BULLYING
    assert flags[-1].subject_ids == (child,) and flags[-1].excerpt_ref is not None
    assert flags[-1].excerpt_ref.id == worry.id
    svc.report_message(w.teacher, reply.id, morning)
    assert flags[-1].source is FlagSource.TEACHER
    svc.report_message(w.parent, reply.id, morning)  # the family has the same button
    assert flags[-1].source is FlagSource.MESSAGE and flags[-1].excerpt_ref.id == reply.id
    # Outsiders cannot open it; a leader can, and the opening is recorded.
    with pytest.raises(NotFound):
        svc.open_thread(w.outsider, t.id, morning)
    with testing.fake_access_log() as seen:
        assert svc.open_thread(w.admin, t.id, morning)["viewer"] == "leader"
    assert seen[0].what == "b5.thread" and seen[0].pupil_ids == (child,)
    assert session.scalar(select(cm.ThreadView).where(cm.ThreadView.thread_id == t.id))
    assert [x["id"] for x in svc.school_threads(w.admin, base.SCHOOL)] == [str(t.id)]
    _set(w, "comms.leaders_see_threads", Level.SCHOOL, base.SCHOOL, False)
    with pytest.raises(NotFound):
        svc.open_thread(w.admin, t.id, morning)
    # Logged: there is no way to change a message; parents cannot close; closed is closed.
    assert not hasattr(svc, "edit_message") and not hasattr(svc, "delete_message")
    with pytest.raises(Forbidden):
        svc.close_thread(w.parent, t.id, morning)
    svc.close_thread(w.teacher, t.id, morning)
    with pytest.raises(Refused):
        svc.send_message(w.parent, t.id, "One more thing", client_key="r3", now=morning)
    assert svc.my_threads(w.parent, morning)[0]["status"] == "closed"
    _set(w, "comms.parent_messaging", Level.SCHOOL, base.SCHOOL, False)
    with pytest.raises(Refused):
        svc.start_thread(w.parent, child, other_id=w.teacher, topic="x", body="x",
                         client_key="t9", now=morning)


def test_voice_notes_and_translations_the_teacher_checks(
        world: World, session: Session, fakes: tuple[list[testing.RaisedFlag],
                                                     testing.FakeFileStore]) -> None:
    w = world
    _, store = fakes
    echo = _Echo("Thank you. Please read with him tonight.")
    svc = _comms(w, session, provider=echo)
    t = svc.start_thread(w.teacher, w.pupils[0], other_id=w.parent, topic="القراءة",
                         body="شكرًا لكم", client_key="v1", now=NOW)
    f = svc.upload_voice(w.parent, t.id, content_type="audio/webm", data=b"voice-bytes")
    assert f.purpose == "b5.voice_note" and f.pupil_id == w.pupils[0]
    with pytest.raises(Refused):
        svc.upload_voice(w.parent, t.id, content_type="text/plain", data=b"x")
    m = svc.send_message(w.parent, t.id, "", client_key="v2", now=NOW, voice_file_id=f.id)
    assert svc.voice_url(w.teacher, m.id, NOW).startswith("https://files.test/")
    with pytest.raises(NotFound):
        svc.voice_url(w.outsider, m.id, NOW)
    # AI translation drafts are teacher-only and need the AI gate.
    with pytest.raises(Refused):  # B9 has not bound ai_access: refused by default
        svc.draft_translation(w.teacher, t.id, "اقرأ معه الليلة من فضلك")
    with testing.fake_ai_access(allow=True):
        d = svc.draft_translation(w.teacher, t.id, "اقرأ معه الليلة من فضلك")
        assert d["language"] == "en" and d["text"] == echo.reply
        with pytest.raises(Forbidden):
            svc.draft_translation(w.parent, t.id, "Please read with him")
    sent = svc.send_message(w.teacher, t.id, "اقرأ معه الليلة من فضلك", client_key="v3",
                            now=NOW, translation=d["text"])
    assert sent.translation_kind == "sender_reviewed" and sent.translation_language == "en"
    with pytest.raises(Refused):  # a "translation" in the same language is refused
        svc.send_message(w.teacher, t.id, "Hello", client_key="v4", now=NOW,
                         translation="Hello again")
    # Erasing the pupil removes the voice note from the store.
    entry = privacy.entry_for("comms_threads")
    assert entry is not None and entry.erase_fn is not None and entry.export_fn is not None
    exported = entry.export_fn(session, w.pupils[0])
    assert any(m["voice_note"] for m in exported[0]["messages"])
    assert entry.erase_fn(session, w.pupils[0]) == 1
    assert f.id not in store.files


# ---- the weekly family message --------------------------------------------------------------

def test_weekly_message_is_drafted_approved_sent_and_counted(
        world: World, session: Session, fakes: tuple[list[testing.RaisedFlag],
                                                     testing.FakeFileStore]) -> None:
    w, svc = world, _comms(world, session)
    child = w.pupils[0]
    _practise(w, child, w.standards[3], NOW - timedelta(hours=1))
    rows = svc.build_week(w.teacher, base.CLASS, "arabic", NOW)
    assert len(rows) == len(w.pupils)
    assert svc.build_week(None, base.CLASS, "arabic", NOW)[0].id == rows[0].id  # idempotent
    mine = next(r for r in rows if r.pupil_id == child)
    assert mine.status == "draft" and str(w.standards[3]) in mine.worked_on
    others = [r for r in rows if r.pupil_id != child]
    assert all(r.status == "skipped" and r.skipped_reason == "no_family_linked"
               for r in others)  # only pupils[0] has a linked parent
    view = svc.class_week(w.teacher, base.CLASS, "arabic", NOW)
    shown = next(m for m in view["messages"] if m["pupil_id"] == str(child))
    assert shown["worked_on"][0]["text_ar"] and shown["tip"]["ar"] and shown["tip"]["en"]
    text = json.dumps(view)
    for banned in ("score", "band", "percent", "rank"):
        assert banned not in text
    with pytest.raises(Forbidden):
        svc.class_week(w.outsider, base.CLASS, "arabic", NOW)
    # Edits: only this week's standards, a known tip, a note in one language plus its other.
    with pytest.raises(Refused):
        svc.edit_weekly(w.teacher, mine.id, worked_on=[uuid.uuid4()], next_steps=[],
                        tip_key=None, note=None)
    svc.edit_weekly(w.teacher, mine.id, worked_on=[w.standards[3]], next_steps=[],
                    tip_key="arabic.retell", note="أحسنت مريم في القراءة هذا الأسبوع",
                    note_other="Mariam read really well this week")
    with pytest.raises(Refused):
        svc.edit_weekly(w.teacher, mine.id, worked_on=[], next_steps=[], tip_key=None,
                        note="He hits her at home")
    # Not approved: the send run sends nothing.
    assert svc.send_due(THURSDAY) == 0
    assert svc.approve_weekly(w.teacher, base.CLASS, [mine.id], NOW) == 1
    assert svc.approve_weekly(w.teacher, base.CLASS, [mine.id], NOW) == 0
    assert svc.send_due(NOW) == 0  # Monday: before the school's send day
    assert svc.send_due(THURSDAY) == 1 and svc.send_due(THURSDAY) == 0
    got = svc.weekly_for_parent(w.parent, child, THURSDAY)
    assert len(got) == 1 and got[0]["note_en"] == "Mariam read really well this week"
    assert "status" not in got[0] and got[0]["read"] is False
    with pytest.raises(NotFound):
        svc.weekly_for_parent(w.parent, w.pupils[1], THURSDAY)
    with pytest.raises(Refused):
        svc.edit_weekly(w.teacher, mine.id, worked_on=[], next_steps=[], tip_key=None,
                        note=None)  # sent is final
    reach = svc.reach(w.teacher, base.CLASS, None, THURSDAY)
    assert reach["families_linked"] == 1 and reach["families_reached"] == 0
    svc.open_weekly(w.parent, mine.id, THURSDAY)
    reach = svc.reach(w.teacher, base.CLASS, None, THURSDAY)
    assert reach["families_reached"] == 1 and reach["reach_share"] == 1.0
    assert reach["messages"] == {"sent": 1, "skipped": len(w.pupils) - 1}
    # The one-tap week summary for the parent.
    summary = family_week(svc, _portfolio(w, session), w.parent, child, THURSDAY)
    assert summary["weekly_message"]["id"] == str(mine.id)
    assert summary["messages_unread"] == 0
    # A second subject's message is shown beside the first, not instead of it.
    other = next(r for r in svc.build_week(w.teacher, base.CLASS, "islamic", NOW)
                 if r.pupil_id == child)
    svc.approve_weekly(w.teacher, base.CLASS, [other.id], NOW)
    assert svc.send_due(THURSDAY) == 1
    both = family_week(svc, _portfolio(w, session), w.parent, child, THURSDAY)
    assert [m["subject"] for m in both["weekly_messages"]] == ["arabic", "islamic"]
    with pytest.raises(NotFound):
        family_week(svc, _portfolio(w, session), w.parent, w.pupils[1], THURSDAY)


def test_weekly_note_translation_is_an_ai_draft_the_teacher_approves(
        world: World, session: Session, fakes: object) -> None:
    w = world
    echo = _Echo("أحسنت [NAME1] في القراءة.")
    svc = _comms(w, session, provider=echo)
    rows = svc.build_week(w.teacher, base.CLASS, "arabic", NOW)
    mine = next(r for r in rows if r.pupil_id == w.pupils[0])
    name = svc.directory.pupil_names(base.SCHOOL, [w.pupils[0]])[w.pupils[0]]
    svc.edit_weekly(w.teacher, mine.id, worked_on=[], next_steps=[], tip_key=None,
                    note=f"{name} read well this week.")
    svc.approve_weekly(w.teacher, base.CLASS, [mine.id], NOW)
    with testing.fake_ai_access(allow=True):
        m = svc.draft_weekly_translation(w.teacher, mine.id)
    assert m.note_ai_drafted and m.note_ar == f"أحسنت {name} في القراءة."
    assert m.status == "draft"  # back to the teacher for approval
    assert name not in echo.sent[0].user  # the child's name never reaches the model
    with testing.fake_ai_access(allow=False), pytest.raises(Refused):
        svc.draft_weekly_translation(w.teacher, mine.id)
    _set(w, "comms.weekly_message", Level.CLASS, base.CLASS, False)
    with pytest.raises(Refused):
        svc.build_week(w.teacher, base.CLASS, "arabic", NOW)


# ---- the KG-6 portfolio ---------------------------------------------------------------------

def test_portfolio_consent_access_review_and_erasure(
        world: World, session: Session, fakes: tuple[list[testing.RaisedFlag],
                                                     testing.FakeFileStore]) -> None:
    w, port = world, _portfolio(world, session)
    flags, store = fakes
    child, other = w.pupils[0], w.pupils[1]
    # Media need a parent's recorded consent first.
    with pytest.raises(ps.Refused):
        port.upload(w.teacher, base.CLASS, child, kind="photo", filename="model.jpg",
                    content_type="image/jpeg", data=b"\xff\xd8\xffjpeg")
    note = port.add_item(w.teacher, base.CLASS, child, kind="note", file_id=None,
                         caption="Built a strong bridge from straws", caption_language="en",
                         standard_ids=[w.standards[0]], share_with_family=True,
                         client_key="i1", now=NOW)
    assert note.status == "published" and note.area == "learning"
    service = port.add_item(w.teacher, base.CLASS, child, kind="note", file_id=None,
                            caption="Helped at the Ramadan food drive", caption_language="en",
                            standard_ids=[], share_with_family=True, client_key="i0",
                            now=NOW, area="community_service")
    assert service.area == "community_service"  # life beyond lessons counts too (QNV-6)
    with pytest.raises(ps.Refused):
        port.add_item(w.teacher, base.CLASS, child, kind="note", file_id=None, caption="x",
                      caption_language="en", standard_ids=[], share_with_family=True,
                      client_key="i9", now=NOW, area="ranking")
    assert port.set_media_consent(w.parent, child, True, NOW) == "given"
    with pytest.raises(ps.NotFound):
        port.set_media_consent(w.parent, other, True, NOW)  # not their child
    f = port.upload(w.teacher, base.CLASS, child, kind="photo", filename="model.jpg",
                    content_type="image/jpeg", data=b"\xff\xd8\xffjpeg")
    photo = port.add_item(w.teacher, base.CLASS, child, kind="photo", file_id=f.id,
                          caption="الجسر", caption_language="ar", standard_ids=[],
                          share_with_family=True, client_key="i2", now=NOW)
    with pytest.raises(ps.NotFound):  # a file about another child cannot be attached
        port.add_item(w.teacher, base.CLASS, other, kind="photo", file_id=f.id, caption=None,
                      caption_language=None, standard_ids=[], share_with_family=True,
                      client_key="i3", now=NOW)
    # The family sees their own child's published items, with short-lived links.
    fam = port.for_family(w.parent, child)
    assert {i["id"] for i in fam["items"]} == {str(photo.id), str(note.id), str(service.id)}
    shown = next(i for i in fam["items"] if i["id"] == str(photo.id))
    assert shown["file_url"].startswith("https://files.test/")
    with pytest.raises(ps.NotFound):
        port.for_family(w.parent, other)
    with pytest.raises(ps.Forbidden):
        port.for_staff(w.outsider, base.CLASS, child)
    port.add_family_note(w.parent, photo.id, "He built another one at home!", "fn1", NOW)
    staff_items = port.for_staff(w.teacher, base.CLASS, child)["items"]
    assert next(i for i in staff_items if i["id"] == str(photo.id))["family_notes"]
    port.add_family_note(w.parent, photo.id, "His brother hits him when I'm out", "fn2", NOW)
    assert flags[-1].reason is FlagReason.ABUSE and flags[-1].excerpt_ref is not None
    # Pupils add only where allowed, and the teacher reviews first.
    with pytest.raises(ps.Refused):
        port.add_item(w.teacher, base.CLASS, child, kind="note", file_id=None,
                      caption="My drawing", caption_language="en", standard_ids=[],
                      share_with_family=True, client_key="p1", now=NOW, as_pupil=True)
    _set(w, "portfolio.pupils_can_add", Level.SCHOOL, base.SCHOOL, True)
    mine = port.add_item(w.teacher, base.CLASS, child, kind="note", file_id=None,
                         caption="My drawing", caption_language="en", standard_ids=[],
                         share_with_family=True, client_key="p1", now=NOW, as_pupil=True)
    assert mine.status == "pending" and str(mine.id) not in json.dumps(
        port.for_family(w.parent, child))
    assert port.pending(w.teacher, base.CLASS)[0]["id"] == str(mine.id)
    port.review(w.teacher, mine.id, publish=True, teacher_comment="Next: label the parts.",
                now=NOW)
    assert str(mine.id) in json.dumps(port.for_family(w.parent, child))
    # Withdrawing consent hides media and deletes their files at once.
    port.set_media_consent(w.parent, child, False, NOW)
    assert f.id not in store.files
    assert session.get(pm.Item, photo.id).status == "hidden"  # type: ignore[union-attr]
    # Grades above the school's portfolio range have none.
    _set(w, "portfolio.max_grade", Level.SCHOOL, base.SCHOOL, 3)
    with pytest.raises(ps.Refused):
        port.for_staff(w.teacher, base.CLASS, child)
    # PDPPL export and erase cover the portfolio and its files.
    _set(w, "portfolio.max_grade", Level.SCHOOL, base.SCHOOL, 6)
    port.set_media_consent(w.parent, child, True, NOW + timedelta(minutes=1))
    f2 = port.upload(w.teacher, base.CLASS, child, kind="audio", filename="reading.webm",
                     content_type="audio/webm", data=b"audio")
    port.add_item(w.teacher, base.CLASS, child, kind="audio", file_id=f2.id, caption=None,
                  caption_language=None, standard_ids=[], share_with_family=True,
                  client_key="i4", now=NOW)
    entry = privacy.entry_for("portfolio_items")
    assert entry is not None and entry.export_fn and entry.erase_fn
    assert len(entry.export_fn(session, child)) == 5
    assert entry.erase_fn(session, child) == 5 and f2.id not in store.files


def test_every_b5_table_is_classified_and_pupil_tables_registered() -> None:
    import app.models  # noqa: F401
    tables = [t for t in app.models.__dict__.get("__all__", [])]
    assert "comms_models" in tables and "portfolio_models" in tables
    from app.db import Base
    for name, table in Base.metadata.tables.items():
        if not name.startswith(("comms_", "portfolio_")):
            continue
        assert privacy.classification_of(name) is not None, name
        if "pupil_id" in table.c:
            assert privacy.entry_for(name) is not None, name


def test_the_parent_role_is_needed_for_family_views(world: World, session: Session) -> None:
    w, svc = world, _comms(world, session)
    second = _new_parent(w, session, w.pupils[1])
    assert svc.notices_for_parent(second, w.pupils[1], NOW) == []
    assert any(m.role is Role.PARENT for m in svc.directory.memberships_for(second))
    with pytest.raises(NotFound):
        svc.weekly_for_parent(second, w.pupils[0], NOW)
