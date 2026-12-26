"""Fill a private database with one invented school, so Rasikh can be shown with life in it.

    createdb rasikh_demo && export EXAMUTOR_DATABASE_URL=postgresql+psycopg://.../rasikh_demo
    uv run alembic upgrade heads
    uv run python -m app.modules.standards.importer --all
    uv run python -m scripts.seed_demo_school [--out demo.json] [--names ar]

"Rasikh Demo School" and everyone in it is made up. The pupils stay marked as generated in the
database, the addresses are example.com, and the questions are simple ones written here, never
official material. It works through the real API as each person would, with the server's clock set
to the day each thing happened, so every rule applies. It refuses to run outside development.

The school has six classes from KG to Grade 11, so every stage has a screen to show: KG2 and
Grade 2 (large type, letter practice, picture sign-in), two Grade 5 classes with a term of
checks, practice, homework and family messages, Grade 8, and Grade 11 (tracks and pathways).
`--names ar` writes the invented names in Arabic script, for a demo given in Arabic.
"""

import argparse
import json
import random
import re
import uuid
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.api.deps import get_limiter
from app.config import get_settings
from app.core.email import FakeEmailSender
from app.db import make_engine
from app.main import app
from app.modules.identity.models import User
from app.modules.identity.service import IdentityService
from app.modules.learning_loop.api import get_clock as loop_clock
from app.modules.library.api import get_clock as library_clock
from app.modules.schools.models import Pupil

PASSWORD = "correct horse battery staple 42"  # noqa: S105 (throwaway demo database only)
YEAR = "2026-2027"
DOHA = timedelta(hours=3)
NAMES = {"admin": "Ms Reem H", "leader": "Dr Salem A", "maths": "Mr Yousef K",
         "arabic": "Ms Huda M", "english": "Ms Clare B", "welfare": "Ms Aisha T",
         "early": "Ms Fatima N", "primary": "Ms Mariam R", "senior": "Mr Ahmed S",
         "senior2": "Ms Noor J"}
NAMES_AR = {"admin": "أ. ريم ح", "leader": "د. سالم ع", "maths": "أ. يوسف ك",
            "arabic": "أ. هدى م", "english": "أ. كلير ب", "welfare": "أ. عائشة ت",
            "early": "أ. فاطمة ن", "primary": "أ. مريم ر", "senior": "أ. أحمد س",
            "senior2": "أ. نور ج"}
GIRLS = ["Noora", "Maryam", "Aisha", "Hessa", "Fatima", "Sara", "Lina", "Dana", "Reem", "Shaikha",
         "Amna", "Jawaher", "Layla", "Moza", "Haya", "Yasmin", "Lulwa", "Salma"]
BOYS = ["Hamad", "Khalid", "Omar", "Yousef", "Abdulla", "Jassim", "Ali", "Saad", "Nasser", "Rashid",
        "Faisal", "Ibrahim", "Tariq", "Zaid", "Majid", "Karim", "Bilal", "Adam"]
LETTERS = "ABDFHJKMNRSTZ"
GIRLS_AR = ["نورة", "مريم", "عائشة", "حصة", "فاطمة", "سارة", "لينا", "دانة", "ريم", "شيخة",
            "آمنة", "جواهر", "ليلى", "موزة", "هيا", "ياسمين", "لولوة", "سلمى"]
BOYS_AR = ["حمد", "خالد", "عمر", "يوسف", "عبدالله", "جاسم", "علي", "سعد", "ناصر", "راشد",
           "فيصل", "إبراهيم", "طارق", "زيد", "ماجد", "كريم", "بلال", "آدم"]
LETTERS_AR = "أبتجحخدرسشصعفقكلمنهـ"[:19]
STAFF = {"root": None, "admin": "school_admin", "leader": "school_leader",
         "maths": "teacher", "arabic": "teacher", "english": "teacher", "welfare": "welfare_team",
         "early": "teacher", "primary": "teacher", "senior": "teacher", "senior2": "teacher"}
# Each class: grade (0 is KG), pupils, and who teaches what for how many lessons a week. The
# first teacher named takes the register.
CLASSES: dict[str, tuple[int, int, list[tuple[str, str, int]]]] = {
    "KG2": (0, 12, [("arabic", "early", 6), ("maths", "early", 5), ("english", "early", 5),
                    ("islamic", "early", 3)]),
    "2A": (2, 14, [("arabic", "primary", 7), ("maths", "primary", 5), ("english", "primary", 5),
                   ("islamic", "primary", 3), ("science", "primary", 3)]),
    "5A": (5, 20, [("maths", "maths", 5), ("arabic", "arabic", 6), ("islamic", "arabic", 4),
                   ("science", "maths", 4), ("english", "english", 6),
                   ("computing", "english", 2)]),
    "5B": (5, 18, [("maths", "maths", 5), ("arabic", "arabic", 6), ("islamic", "arabic", 4),
                   ("science", "maths", 4), ("english", "english", 6),
                   ("computing", "english", 2)]),
    "8A": (8, 16, [("maths", "maths", 5), ("arabic", "arabic", 6), ("islamic", "arabic", 4),
                   ("science", "maths", 4), ("english", "english", 6),
                   ("computing", "english", 2)]),
    "11A": (11, 12, [("maths", "senior", 6), ("science", "senior", 7), ("arabic", "senior2", 5),
                     ("english", "senior2", 5), ("islamic", "senior2", 2),
                     ("computing", "senior2", 2)]),
}


class Clock:
    now = datetime.now(UTC)


def at(day: date, hour: int, minute: int = 0) -> datetime:
    """A time of day in Doha."""
    return datetime(day.year, day.month, day.day, hour, minute, tzinfo=UTC) - DOHA


class NoLimit:
    def allow(self, key: str, limit: int, window_seconds: int) -> bool:
        return True

    def count(self, key: str, window_seconds: int) -> int:
        return 0


class Person:
    """One signed-in person. Any refusal stops the script: a demo with holes is no demo."""

    def __init__(self, email: str | None = None, pupil: dict[str, Any] | None = None) -> None:
        self.c = TestClient(app, headers={"Origin": "http://localhost:3000"})
        path, body = (("auth/login", {"email": email, "password": PASSWORD}) if email else
                      ("schools/pupil-sign-in", {k: (pupil or {})[k]
                                                 for k in ("username", "secret")}))
        r = self.c.post(f"/api/v1/{path}", json=body)
        if r.status_code != 200:
            raise SystemExit(f"{email or 'pupil'} could not sign in: {r.text}")
        self.c.headers["X-CSRF-Token"] = r.json()["csrf_token"]

    def __call__(self, method: str, path: str, body: Any = None) -> Any:
        r = self.c.request(method, f"/api/v1{path}", json=body,
                           headers={"Idempotency-Key": uuid.uuid4().hex})
        if r.status_code >= 400:
            raise SystemExit(f"{method} {path}: {r.status_code} {r.text[:600]}")
        return r.json() if r.content and "json" in r.headers.get("content-type", "") else None


# ---- questions written for the demo ---------------------------------------------------------

Q = dict[str, Any]


def _mc(rng: random.Random, stem: str, right: int | str, wrong: list[int | str], why: str,
        hint: str) -> Q:
    options = [str(right), *dict.fromkeys(str(w) for w in wrong if str(w) != str(right))][:4]
    rng.shuffle(options)
    return {"stem": stem, "options": options, "answers": ["ABCDE"[options.index(str(right))]],
            "language": "en", "explanation": why, "hints": [hint]}


def place_value(rng: random.Random) -> Q:
    digits = rng.sample(range(1, 10), 6)
    n = int("".join(map(str, digits)))
    i = rng.randrange(0, 5)
    value = digits[i] * 10 ** (5 - i)
    return _mc(rng, f"In the number {n:,}, what is the value of the digit {digits[i]}?",
               f"{value:,}", [f"{value // 10:,}", f"{value * 10:,}", str(digits[i])],
               f"The digit {digits[i]} stands for {value:,}.",
               "Write the number in a place value table.")


def order_of_operations(rng: random.Random) -> Q:
    a, b, c = rng.randint(3, 20), rng.randint(2, 9), rng.randint(2, 9)
    return _mc(rng, f"Work out {a} + {b} × {c}.", a + b * c, [(a + b) * c, a * b + c, a + b + c],
               f"Multiply first: {b} × {c} = {b * c}. Then add {a}.",
               "Which part do you work out first?")


def long_multiplication(rng: random.Random) -> Q:
    a, b = rng.randint(112, 489), rng.randint(12, 48)
    return _mc(rng, f"A school buys {b} boxes of {a} pencils. How many pencils is that?", a * b,
               [a * (b // 10) + a * (b % 10), a * b + a, a * (b - 10)],
               f"{a} × {b} = {a} × {b // 10 * 10} + {a} × {b % 10} = {a * b}.",
               f"Split {b} into tens and ones.")


def add_fractions(rng: random.Random) -> Q:
    d1, d2 = rng.choice([(2, 3), (3, 4), (2, 5), (4, 5), (3, 5), (5, 6), (3, 7), (2, 7)])
    n1, n2 = rng.randint(1, d1 - 1), rng.randint(1, d2 - 1)
    top, bottom = n1 * d2 + n2 * d1, d1 * d2
    return _mc(rng, f"Work out {n1}/{d1} + {n2}/{d2}. Leave the answer over {bottom}.",
               f"{top}/{bottom}",
               [f"{n1 + n2}/{d1 + d2}", f"{n1 + n2}/{bottom}", f"{top + 1}/{bottom}"],
               f"Change both to {bottom}ths, then add the tops.",
               f"Both fractions can be written over {bottom}.")


MATHS: dict[str, Callable[[random.Random], Q]] = {
    "MA.G05.01.03": place_value, "MA.G05.01.04": order_of_operations,
    "MA.G05.02.02": long_multiplication, "MA.G05.03.01": add_fractions}
ARABIC = {  # adad and taraduf, the plural of a word, and words from one root
    "AR.G05.02.03": [("ما مرادف كلمة «سعيد»؟", "مسرور", ["حزين", "بعيد", "طويل"]),
                     ("ما ضد كلمة «واسع»؟", "ضيّق", ["كبير", "عميق", "جديد"]),
                     ("ما مرادف كلمة «منزل»؟", "بيت", ["شارع", "حديقة", "باب"]),
                     ("ما ضد كلمة «سريع»؟", "بطيء", ["قوي", "قريب", "خفيف"]),
                     ("ما مرادف كلمة «شجاع»؟", "جريء", ["خائف", "كسول", "هادئ"]),
                     ("ما ضد كلمة «نهار»؟", "ليل", ["شمس", "صباح", "ظهر"])],
    "AR.G05.02.01": [("أي كلمة مشتقة من الجذر «كتب»؟", "مكتبة", ["كبير", "ملعب", "تاجر"]),
                     ("أي كلمة مشتقة من الجذر «علم»؟", "معلّم", ["عمل", "لاعب", "عالٍ"]),
                     ("أي كلمة مشتقة من الجذر «لعب»؟", "ملعب", ["لبن", "عنب", "علبة"]),
                     ("أي كلمة مشتقة من الجذر «درس»؟", "مدرسة", ["سرد", "سدرة", "رسم"]),
                     ("أي كلمة مشتقة من الجذر «زرع»؟", "مزرعة", ["عزيز", "رعد", "زهرة"]),
                     ("أي كلمة مشتقة من الجذر «طبخ»؟", "مطبخ", ["خطاب", "بطل", "طائر"])]}


class Demo:
    def __init__(self, seed: int, names: str = "en") -> None:
        self.rng = random.Random(seed)  # noqa: S311 (made-up marks, not secrets)
        self.arabic_names = names == "ar"
        self.names = NAMES_AR if self.arabic_names else NAMES
        self.today = (datetime.now(UTC) + DOHA).date()
        self.out: dict[str, Any] = {"password": PASSWORD, "staff": {}, "classes": {}}
        self.engine = make_engine()

    def day(self, back: int) -> date:
        """The school day (Sunday to Thursday) at least `back` days ago."""
        d = self.today - timedelta(days=back)
        while d.isoweekday() in (5, 6):
            d -= timedelta(days=1)
        return d

    # ---- people ----------------------------------------------------------------------------

    def accounts(self) -> None:
        mail = FakeEmailSender()
        people = [*STAFF, "authority", "authority2", "parent", "parent2"]
        with sessionmaker(self.engine)() as db:
            svc = IdentityService(db, mail, get_settings())
            for who in people:
                email = f"{who}@demo.example.com"
                svc.register_guardian(email, PASSWORD, True, True)
                found = re.search(r"token=(\S+)", mail.sent[-1].text)
                if found is None:
                    raise SystemExit(f"{email} exists already: use an empty database")
                svc.verify_email(found.group(1))
                self.out["staff"][who] = email
            root = db.scalar(select(User).where(User.email == self.out["staff"]["root"]))
            if root is None:
                raise SystemExit("no root account")
            root.role = "admin"
            db.commit()

    def person(self, who: str) -> Person:
        return Person(self.out["staff"][who])

    def school(self) -> None:
        root = self.person("root")
        mail = self.out["staff"]
        nation = root("POST", "/schools/admin/authorities", {
            "level": "nation", "kind": "nation", "name": "Demo authority",
            "name_ar": "جهة تعليمية تجريبية"})["id"]
        for who in ("authority", "authority2"):
            root("PUT", f"/schools/admin/authorities/{nation}/admins", {"email": mail[who]})
        org = root("POST", "/schools/admin/organisations", {
            "name": "Rasikh Demo School", "name_ar": "مدرسة راسخ التجريبية", "nation_id": nation,
            "curriculum_type": "national", "controller_name": "Rasikh Demo School"})["id"]
        root("PUT", f"/schools/orgs/{org}/staff", {
            "email": mail["admin"], "name": self.names["admin"], "role": "school_admin"})
        self.out |= {"nation": nation, "org": org}
        self.org = org
        admin = self.admin = self.person("admin")
        for who, role in STAFF.items():
            if role and who != "admin":
                admin("PUT", f"/schools/orgs/{org}/staff", {
                    "email": mail[who], "role": role, "name": self.names[who]})
        admin("PUT", f"/schools/calendars/school/{org}/{YEAR}", {
            "structure": "two_semesters", "terms": [
                {"name": "Semester 1", "name_ar": "الفصل الأول", "starts_on": "2026-08-30",
                 "ends_on": "2027-01-21"},
                {"name": "Semester 2", "name_ar": "الفصل الثاني", "starts_on": "2027-01-31",
                 "ends_on": "2027-06-17"}]})
        for name, (grade, size, taught) in CLASSES.items():
            self.add_class(name, grade, size, list(dict.fromkeys(who for _, who, _ in taught)))
        first, second = self.out["classes"]["5A"]["pupils"], self.out["classes"]["8A"]["pupils"]
        for email, pupil in (("parent", first[0]), ("parent", second[0]), ("parent2", first[1])):
            admin("PUT", f"/schools/orgs/{org}/parent-links", {
                "email": mail[email], "pupil_id": pupil["pupil_id"]})
        self.maths, self.arabic = self.person("maths"), self.person("arabic")
        self.leader, self.parent = self.person("leader"), self.person("parent")
        self.authority = self.person("authority")
        self.teachers = {"maths": self.maths, "arabic": self.arabic} | {
            who: self.person(who) for who in ("english", "early", "primary", "senior", "senior2")}

    def add_class(self, name: str, grade: int, size: int, teachers: list[str]) -> None:
        cls = self.admin("POST", f"/schools/orgs/{self.org}/classes", {
            "name": name, "grade": grade, "academic_year": YEAR})["id"]
        for who in teachers:
            self.admin("PUT", f"/schools/classes/{cls}/teachers", {
                "email": self.out["staff"][who]})
        signs = self.admin("POST", f"/schools/classes/{cls}/generated-pupils",
                           {"count": size})["sign_ins"]
        girls, boys, letters = ((GIRLS_AR, BOYS_AR, LETTERS_AR) if self.arabic_names
                                else (GIRLS, BOYS, LETTERS))
        firsts = self.rng.sample(girls, size - size // 2) + self.rng.sample(boys, size // 2)
        self.rng.shuffle(firsts)
        with sessionmaker(self.engine)() as db:  # first names only; the rows stay "generated"
            for s, first in zip(signs, firsts, strict=True):
                row = db.get(Pupil, uuid.UUID(s["pupil_id"]))
                if row is None:
                    raise SystemExit("a pupil is missing")
                row.display_name = s["name"] = f"{first} {self.rng.choice(letters)}"
            db.commit()
        self.out["classes"][name] = {"id": cls, "grade": grade, "teacher": teachers[0],
                                     "pupils": signs}

    # ---- the week --------------------------------------------------------------------------

    def timetable(self) -> None:
        t, mail = "/timetable", self.out["staff"]
        subjects = {s["code"]: s["id"] for s in self.admin(
            "POST", f"{t}/schools/{self.org}/subjects/standard")}
        starts = ["07:15", "08:05", "08:55", "10:05", "10:55", "11:45", "12:35"]
        ends = ["08:00", "08:50", "09:40", "10:50", "11:40", "12:30", "13:20"]
        self.admin("PUT", f"{t}/schools/{self.org}/periods?year={YEAR}", {"periods": [
            {"weekday": d, "seq": i + 1, "label": f"P{i + 1}", "starts_at": a, "ends_at": b}
            for d in (7, 1, 2, 3, 4) for i, (a, b) in enumerate(zip(starts, ends, strict=True))]})
        for name, c in self.out["classes"].items():
            for code, who, n in CLASSES[name][2]:
                self.admin("POST", f"{t}/classes/{c['id']}/allocations", {
                    "subject_id": subjects[code], "teacher_email": mail[who],
                    "periods_per_week": n})
        self.admin("POST", f"{t}/schools/{self.org}/solve?year={YEAR}", {"apply": True})

    def registers(self) -> None:
        for back in range(1, 15):
            d = self.today - timedelta(days=back)
            if d.isoweekday() in (5, 6):
                continue
            Clock.now = at(d, 7, 40)
            for c in self.out["classes"].values():
                marks = []
                for i, p in enumerate(c["pupils"]):
                    roll = self.rng.random()
                    away = roll < (0.3 if i == 7 else 0.03)
                    marks.append({"pupil_id": p["pupil_id"],
                                  "status": "excused" if away else
                                  "late" if roll > 0.96 else "present",
                                  **({"reason": "illness"} if away else {})})
                self.teachers[c["teacher"]]("PUT", f"/attendance/classes/{c['id']}/days/{d}",
                                            {"marks": marks})

    # ---- learning ----------------------------------------------------------------------------

    def questions(self) -> None:
        cls = self.out["classes"]["5A"]["id"]
        self.std = {s["code"]: s["id"] for s in self.maths(
            "GET", f"/assignments/classes/{cls}/standards")}
        self.out["standards"] = {c: self.std[c] for c in (*MATHS, *ARABIC)}
        Clock.now = at(date(2026, 9, 1), 9)
        for code, make in MATHS.items():
            seen: set[str] = set()
            for use, level in [("check", "medium")] * 8 + [
                    ("practice", x) for x in ("easy", "medium", "hard") for _ in range(4)]:
                q = make(self.rng)
                while q["stem"] in seen or len(q["options"]) < 4:
                    q = make(self.rng)
                seen.add(q["stem"])
                self.write(self.authority if use == "check" else self.maths,
                           {**q, "use": use, "level": level}, code, use == "check")
        for code, rows in ARABIC.items():
            for stem, right, wrong in rows:
                q = _mc(self.rng, stem, right, list(wrong), f"الإجابة الصحيحة: {right}.",
                        "اقرأ الكلمة في جملة من عندك.")
                self.write(self.arabic, {**q, "language": "ar"}, code)
        # A second person reads every question before a pupil can meet it.
        for who, place in ((self.leader, f"school/{self.org}"),
                           (self.person("authority2"), f"nation/{self.out['nation']}")):
            waiting = who("GET", f"/questions/{place}?status=in_review")["questions"]
            who("POST", "/questions/reviews", {"ids": [q["id"] for q in waiting],
                                               "accept": True})

    def write(self, who: Person, q: Q, code: str, nation: bool = False) -> None:
        """Teachers write practice; the authority writes what is kept for checks."""
        place = f"nation/{self.out['nation']}" if nation else f"school/{self.org}"
        made = who("POST", f"/questions/{place}", {**q, "standard_ids": [self.std[code]]})
        who("POST", f"/questions/items/{made['id']}/submit")
        self.answers = {**getattr(self, "answers", {}), q["stem"]: q["answers"][0]}

    def sit(self, pupil: Person, assignment: str, ability: float, when: datetime) -> None:
        Clock.now = when
        s = pupil("POST", f"/loop/assignments/{assignment}/sittings")
        for n in range(40):
            view = pupil("GET", f"/loop/sittings/{s['id']}")
            todo = [q for q in view["questions"] if not q.get("answered")]
            if not todo:
                break
            for q in todo:
                right = self.answers[q["stem"]]
                say = right if self.rng.random() < ability else self.rng.choice(
                    [k for k in "ABCDE"[:len(q["options"])] if k != right])
                Clock.now += timedelta(seconds=self.rng.randint(20, 55))
                pupil("PUT", f"/loop/sittings/{s['id']}/answers/{q['question_version_id']}",
                      {"answer": say, "revision": n + 1, "time_ms": 30_000})
        pupil("POST", f"/loop/sittings/{s['id']}/submit")

    def checks(self) -> None:
        """A starting check in September, practice, and a check in December: the class has moved."""
        ids = [self.std[c] for c in MATHS]
        checks = f"/questions/nation/{self.out['nation']}/checks"
        self.pupils = {n: [Person(pupil=p) for p in self.out["classes"][n]["pupils"]]
                       for n in ("5A", "5B")}
        able = {n: [min(0.93, max(0.2, self.rng.gauss(0.5, 0.17))) for _ in ps]
                for n, ps in self.pupils.items()}
        for kind, first, gain in (("diagnostic", date(2026, 9, 8), 0.0),
                                  ("check_in", self.day(12), 0.24)):
            opens = first - timedelta(days=2)
            Clock.now = at(opens - timedelta(days=1), 12)
            win = self.authority("POST", checks, {
                "kind": kind, "standard_ids": ids, "per_standard": 3, "supervised": True,
                "locked": True, "opens_at": at(opens, 6).isoformat(),
                "closes_at": at(first + timedelta(days=9), 15).isoformat()})
            for name, people in self.pupils.items():
                Clock.now = at(first, 8)
                a = self.maths("POST", f"/loop/classes/{self.out['classes'][name]['id']}/checks",
                               {"window_id": win["id"]})
                for person, x in zip(people, able[name], strict=True):
                    self.sit(person, a["id"], min(0.97, x + gain), at(first, 9))
        for code, back in (("MA.G05.03.01", 9), ("MA.G05.02.02", 6)):
            d = self.day(back)
            Clock.now = at(d, 12)
            a = self.maths("POST", f"/loop/classes/{self.out['classes']['5A']['id']}/practice", {
                "standard_ids": [self.std[code]], "opens_at": at(d, 12).isoformat(),
                "closes_at": at(d + timedelta(days=5), 20).isoformat()})
            for person, x in list(zip(self.pupils["5A"], able["5A"], strict=True))[:15]:
                self.sit(person, a["id"], min(0.95, x + 0.2), at(d, 16))
        d = self.day(1)
        Clock.now = at(d, 12)
        for who, code in ((self.maths, "MA.G05.01.04"), (self.arabic, "AR.G05.02.03")):
            who("POST", f"/loop/classes/{self.out['classes']['5A']['id']}/practice", {
                "standard_ids": [self.std[code]], "opens_at": at(d, 12).isoformat(),
                "closes_at": at(self.today + timedelta(days=4), 20).isoformat()})
        for back in (7, 0):
            Clock.now = at(self.day(back), 6, 30)
            for name in self.pupils:
                self.maths("POST", f"/profile/classes/{self.out['classes'][name]['id']}/refresh"
                                   "?subject=maths")

    def homework(self) -> None:
        cls = self.out["classes"]["5A"]["id"]
        words = [("Fractions at home", "Find two fractions in your kitchen. Add them and show how "
                  "you worked it out.", "MA.G05.03.01", 8, self.maths, 10, [
                      "I found 1/2 a loaf and 1/4 of a melon. 2/4 + 1/4 = 3/4.",
                      "Half a bottle of water and a third of the bread. 3/6 + 2/6 = 5/6."]),
                 ("Plan a class trip", "24 pupils and 3 teachers go to the museum. Tickets are 15 "
                  "riyals and the bus is 350 riyals. How much is the trip? Show each step.",
                  "MA.G05.02.02", 3, self.maths, 10, [
                      "27 people. 27 × 15 = 405. 405 + 350 = 755 riyals.",
                      "24 × 15 = 360, 3 × 15 = 45, bus 350. Together 755 riyals."]),
                 ("كلمات من بيتي", "اكتب خمس جمل عن بيتك، وفي كل جملة كلمة وضدها.",
                  "AR.G05.02.03", 1, self.arabic, 10, [
                      "بيتي كبير وغرفتي صغيرة. في الصيف الجو حار وفي الشتاء بارد.",
                      "المطبخ قريب من الصالة والحديقة بعيدة. أحب النهار ولا أحب الليل."])]
        for title, ask, code, back, teacher, points, answers in words:
            d = self.day(back)
            Clock.now = at(d, 12, 30)
            a = teacher("POST", f"/assignments/classes/{cls}", {
                "kind": "homework", "title": title, "instructions": ask,
                "standard_ids": [self.std[code]], "opens_at": at(d, 13).isoformat(),
                "due_at": at(max(d + timedelta(days=3), self.today + timedelta(days=1))
                             if back < 5 else d + timedelta(days=3), 18).isoformat(),
                "estimated_minutes": 20, "max_points": points, "response_types": ["text", "ink"]})
            teacher("POST", f"/assignments/{a['id']}/publish")
            Clock.now = at(d, 17) if back else Clock.now
            handed = list(enumerate(self.pupils["5A"]))
            for i, p in handed[1:18] if back > 5 else handed[1:12] if back > 1 else handed[4:9]:
                p("PUT", f"/assignments/{a['id']}/me", {"text": answers[i % len(answers)]})
                p("POST", f"/assignments/{a['id']}/me/submit")
            if back <= 5:
                continue
            self.sit_first(a["id"], answers[0])
            for i, s in enumerate(self.out["classes"]["5A"]["pupils"][:15]):
                teacher("PUT", f"/assignments/{a['id']}/pupils/{s['pupil_id']}/feedback", {
                    "points": self.rng.randint(6, 10), "release": True,
                    "comment": "You showed each step, so I could follow your thinking.",
                    "next_steps": [{"text": "Try one where the bottoms are 3 and 5."
                                    if i % 2 else "Check your answer with a picture."}]})

    def sit_first(self, assignment: str, text: str) -> None:
        p = self.pupils["5A"][0]
        p("PUT", f"/assignments/{assignment}/me", {"text": text})
        p("POST", f"/assignments/{assignment}/me/submit")

    def lessons(self) -> None:
        cls = self.out["classes"]["5A"]["id"]
        plan = {
            "review": "Three quick questions on equivalent fractions.",
            "small_steps": "Same bottoms first, then different bottoms.",
            "worked_example": "1/2 + 1/3: change both to sixths, then add the tops.",
            "check_everyone": "Everyone shows 1/4 + 1/2 on their page.",
            "guided_practice": "Four sums in pairs. Say each step to your partner.",
            "independent_practice": "Six sums on your own. Start where you feel sure."}
        for i, (title, code) in enumerate((("Adding fractions with different bottoms",
                                            "MA.G05.03.01"),
                                           ("Multiplying by a two-digit number", "MA.G05.02.02"))):
            Clock.now = at(self.day(2), 14)
            made = self.maths("POST", f"/lessons/schools/{self.org}", {
                "subject": "maths", "grade": 5, "title": title, "language": "en", "draft": {
                    "title": title, "language": "en", "template": "rosenshine-v1",
                    "duration_minutes": 45, "standard_ids": [self.std[code]], "sections": [
                        {"code": c, "pupil_text": {"en": x}} for c, x in plan.items()]}})
            self.maths("POST", f"/lessons/{made['lesson_id']}/publish")
            self.maths("POST", f"/lessons/classes/{cls}/plans", {
                "lesson_id": made["lesson_id"], "planned_for": (self.today + timedelta(days=i)
                                                         ).isoformat(),
                "released_to_pupils": True})

    # ---- families ----------------------------------------------------------------------------

    def families(self) -> None:
        cls, child = self.out["classes"]["5A"]["id"], self.out["classes"]["5A"]["pupils"][0]
        for back in (7, 0):
            Clock.now = at(self.day(back), 9)
            view = self.maths("POST", f"/family/classes/{cls}/weekly/build?subject=maths")
            ready = [m for m in view["messages"] if m["status"] == "draft"]
            for m in ready:
                self.maths("PUT", f"/family/weekly/{m['id']}", {
                    "worked_on": [x["standard_id"] for x in m["worked_on"]],
                    "next_steps": [x["standard_id"] for x in m["next_steps"]],
                    "tip_key": m["tip"]["key"] if m["tip"] else None,
                    "note": "A good week: careful working and clear steps."})
            if ready:  # this week the teacher has read and sent most of them
                self.maths("POST", f"/family/classes/{cls}/weekly/approve",
                           {"message_ids": [m["id"] for m in ready if back
                                            or m["pupil_id"] in {p["pupil_id"] for p in
                                            self.out["classes"]["5A"]["pupils"][:14]}]})
        Clock.now = at(self.day(2), 10)
        self.leader("POST", "/family/notices", {
            "organisation_id": self.org, "audience": "families", "needs_ack": True,
            "title_en": "Winter reading week", "title_ar": "أسبوع القراءة الشتوي",
            "body_en": "Every class reads together for twenty minutes each morning next week. "
                       "Please send a book your child enjoys.",
            "body_ar": "يقرأ كل صف معًا عشرين دقيقة كل صباح في الأسبوع القادم. نرجو إرسال كتاب "
                       "يحبه طفلكم."})
        Clock.now = at(self.day(2), 12)
        with sessionmaker(self.engine)() as db:
            who = str(db.scalar(select(User.id).where(
                User.email == self.out["staff"]["maths"])))
        t = self.parent("POST", "/family/threads", {
            "pupil_id": child["pupil_id"], "other_id": who, "topic": "Fractions homework",
            "body": "Fractions are taking a long time at home. What is the best way to help?"})
        Clock.now = at(self.day(1), 9)
        self.maths("POST", f"/family/threads/{t['id']}/messages", {
            "body": "Thank you for telling me. Ten minutes is enough. Ask your child to draw each "
                    "fraction first, then add."})
        Clock.now = at(self.day(1), 13)
        self.parent("POST", f"/family/threads/{t['id']}/messages", {
            "body": "We will try that tonight. Thank you."})

    def care(self) -> None:
        pupils = self.out["classes"]["5A"]["pupils"]
        Clock.now = at(self.day(3), 11)
        self.maths("POST", f"/safeguarding/orgs/{self.org}/concerns", {
            "pupil_ids": [pupils[7]["pupil_id"]], "category": "attendance", "urgency": "routine",
            "summary": "Often away on the first day of the week and tired in the first lesson."})
        self.maths("POST", f"/reports/classes/{self.out['classes']['5A']['id']}/plans", {
            "pupil_id": pupils[7]["pupil_id"], "subject": "maths", "level": 1,
            "standard_ids": [self.std["MA.G05.03.01"]],
            "actions": "Ten minutes with fraction strips before the lesson, three days a week.",
            "review_on": (self.today + timedelta(days=30)).isoformat()})

    def protection(self) -> None:
        """The school names its student protection officer and a deputy, and records this
        year's dates, as the ministry's policy asks. No telephone number: every one would be
        invented, and a made-up number on a help page is worse than none."""
        ids = {}
        with sessionmaker(self.engine)() as db:
            for who in ("welfare", "leader"):
                ids[who] = str(db.scalar(select(User.id).where(
                    User.email == self.out["staff"][who])))
        self.admin("PUT", f"/schools/orgs/{self.org}/staff", {
            "email": self.out["staff"]["leader"], "role": "welfare_team",
            "name": self.names["leader"]})
        Clock.now = at(date(2026, 9, 2), 9)
        for who, kind, covers in (("welfare", "officer", "KG to Grade 12"),
                                  ("leader", "deputy", "When the officer is away")):
            self.admin("POST", f"/safeguarding/orgs/{self.org}/officers", {
                "person_id": ids[who], "kind": kind, "name": self.names[who], "covers": covers,
                "trained_on": "2026-08-27", "ministry_told_on": "2026-09-01"})
        Clock.now = at(self.day(3), 9)
        self.leader("PUT", f"/safeguarding/orgs/{self.org}/protection-years/{YEAR}", {
            "shared_with_staff_on": "2026-08-27", "shared_with_families_on": "2026-09-06",
            "pupils_taught_on": "2026-09-14", "staff_trained_on": "2026-08-27",
            "staff_trained": len(STAFF) - 1, "backgrounds_checked_on": "2026-08-20",
            "policy_reviewed_on": "2026-08-18"})

    def other_stages(self) -> None:
        """Something to open in Grade 8 and Grade 11, so those pupils' pages are not bare."""
        d = self.day(1)
        Clock.now = at(d, 12, 30)
        for name, who, title, ask in (
                ("8A", "english", "A place I know well",
                 "Write one paragraph about a place you know well. Use three describing words "
                 "and one comparison."),
                ("11A", "senior", "Revision plan for the mock exams",
                 "List the three topics you find hardest in maths and say what you will do "
                 "about each one this week.")):
            cls, teacher = self.out["classes"][name]["id"], self.teachers[who]
            prefix = "EN." if who == "english" else "MA."
            standard = next(x["id"] for x in teacher(
                "GET", f"/assignments/classes/{cls}/standards") if x["code"].startswith(prefix))
            a = teacher("POST", f"/assignments/classes/{cls}", {
                "kind": "homework", "title": title, "instructions": ask,
                "standard_ids": [standard],
                "opens_at": at(d, 13).isoformat(),
                "due_at": at(self.today + timedelta(days=3), 18).isoformat(),
                "estimated_minutes": 25, "max_points": 10, "response_types": ["text"]})
            teacher("POST", f"/assignments/{a['id']}/publish")
        # Grade 11: the track each family chose at enrolment, and a few pupils' own interests.
        seniors = self.out["classes"]["11A"]
        Clock.now = at(date(2026, 9, 6), 10)
        for i, p in enumerate(seniors["pupils"]):
            self.teachers["senior"](
                "PUT", f"/readiness/classes/{seniors['id']}/pupils/{p['pupil_id']}/track",
                {"track": ("scientific", "technological", "humanities")[i % 3],
                 "reason": "The family's choice at enrolment"})
        some = [x["id"] for x in self.admin("GET", "/readiness/pathways").get("pathways", [])]
        Clock.now = at(self.day(4), 17)
        for i, p in enumerate(seniors["pupils"][:5]):
            if some:
                Person(pupil=p)("PUT", f"/readiness/classes/{seniors['id']}/mine/interests",
                                {"pathway_ids": [some[(i + k) % len(some)] for k in range(2)]})

    def results(self) -> None:
        Clock.now = at(self.day(1), 14)
        for preview in (True,):
            self.leader("POST", f"/reports/orgs/{self.org}/snapshots", {
                "subject": "maths", "school_year": 2026, "period_seq": 1, "preview": preview})
        cls, pupils = self.out["classes"]["5A"]["id"], self.out["classes"]["5A"]["pupils"]
        for back, code in ((8, "MA.G05.03.01"), (4, "MA.G05.02.02"), (1, "MA.G05.03.01")):
            Clock.now = at(self.day(back), 10)
            self.maths("POST", f"/evidence/classes/{cls}/checks", {
                "kind": "in_class", "mode": "written", "title": "Exit question",
                "standard_ids": [self.std[code]], "supervised": True, "results": [
                    {"pupil_id": p["pupil_id"], "standard_id": self.std[code],
                     "outcome": self.rng.choices(["secure", "developing", "not_yet"],
                                                 [6, 3, 1])[0]} for p in pupils]})
        Clock.now = at(self.day(0), 7)
        self.leader("POST", f"/evidence/orgs/{self.org}/packs?school_year=2026")

    def run(self) -> dict[str, Any]:
        for step in (self.accounts, self.school, self.timetable, self.registers, self.questions,
                     self.checks, self.homework, self.lessons, self.families, self.care,
                     self.protection, self.other_stages, self.results):
            step()
            print(f"done: {step.__name__}", flush=True)
        return self.out


def main() -> None:
    if get_settings().env != "development":
        raise SystemExit("The demo school is for a private development database only.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--out", default="var/demo-school.json")
    parser.add_argument("--names", choices=("en", "ar"), default="en",
                        help="write the invented names in Latin letters (en) or Arabic (ar)")
    args = parser.parse_args()
    for dep in (loop_clock, library_clock):
        app.dependency_overrides[dep] = lambda: lambda: Clock.now
    app.dependency_overrides[get_limiter] = lambda: NoLimit()
    # The demo staff sign in with a password alone, so the script and whoever shows the demo can
    # sign in without setting up an authenticator for invented people.
    demo_settings = get_settings().model_copy(update={"staff_mfa_enforced": False})
    app.dependency_overrides[get_settings] = lambda: demo_settings
    out = Demo(args.seed, args.names).run()
    # backend/var is git-ignored, so on a fresh checkout (CI, a new Codespace) it is not there yet.
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    # The national and regional view is empty without figures. Add the synthetic ones (fictional
    # schools, generated results, labelled as such on every screen) so that view can be shown too.
    from app.modules.national.seed import run as seed_national_demo
    for line in seed_national_demo():
        print(line)
    print(f"Ready. Sign-ins are in {args.out}")
    print("Start the API with EXAMUTOR_STAFF_MFA_ENFORCED=false to sign in as the demo staff "
          "with a password alone.")


if __name__ == "__main__":
    main()
