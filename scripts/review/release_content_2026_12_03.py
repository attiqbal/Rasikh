"""Release the draft lessons, study plans, flashcard decks, essay prompts and tutor playbooks of
the live courses (SAT, GRE, GMAT), on Atif's written approval of 2026-12-03.

Atif, project thread, 2026-12-03 21:20 UTC: "release the draft content and make the flashcards
live". This script flips `draft` to `approved` and records who approved it, when and by what
method (`owner-release-v1`, invariant 3), in each file and in `content/<exam>/review/
release-2026-12-03.json`. Nothing else in the content changes, and versions stay as they are:
a draft has never been shown as released, so this is its first approval, not an edit
(invariant 4). CFA is not a live course and is left alone. Questions are not touched: draft
questions keep their own key-check route.

Run from the repo root: `python scripts/review/release_content_2026_12_03.py` (idempotent).
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXAMS = ("sat", "gre", "gmat")
DATE = "2026-12-03"
METHOD_ID = "owner-release-v1"
REVIEWER = "Atif (owner release approval 2026-12-03)"
METHOD = (
    "Released on the owner's written approval in the project thread (2026-12-03 21:20 UTC: "
    "'release the draft content and make the flashcards live'). The content is original and "
    "AI-assisted; it was checked by independent AI reviews and by the repository's content "
    "tests (worked steps, links, no copied exam-board text, no official-score claims), not read "
    "line by line by a person. Status changed from draft to approved; nothing else changed."
)


def _format_of(raw: str, data: object) -> tuple[int, bool]:
    for indent in (2, 1, 4):
        for ascii_ in (False, True):
            text = json.dumps(data, indent=indent, ensure_ascii=ascii_)
            if raw in (text, text + "\n"):
                return indent, ascii_
    return 2, False


def _write(path: Path, data: object, raw: str) -> None:
    indent, ascii_ = _format_of(raw, json.loads(raw))
    text = json.dumps(data, indent=indent, ensure_ascii=ascii_)
    path.write_text(text + ("\n" if raw.endswith("\n") else ""), encoding="utf-8")


def _stamp(entry: dict) -> None:
    entry["status"] = "approved"
    entry["reviewer"] = REVIEWER
    entry["review_date"] = DATE
    entry["review_method"] = f"{METHOD_ID}: {METHOD}"


def release(exam: str) -> list[dict]:
    done: list[dict] = []
    base = ROOT / "content" / exam

    for kind in ("lessons", "plans"):
        for path in sorted((base / kind).glob("*.json")):
            raw = path.read_text(encoding="utf-8")
            data = json.loads(raw)
            if not isinstance(data, dict) or data.get("status") != "draft":
                continue
            _stamp(data)
            _write(path, data, raw)
            done.append({"kind": kind[:-1], "id": data.get("lesson_id") or data.get("plan_id"),
                         "version": data.get("version"), "file": str(path.relative_to(ROOT))})

    for path in sorted((base / "flashcards").glob("*.json")):
        raw = path.read_text(encoding="utf-8")
        data = json.loads(raw)
        if data.get("status") != "draft":
            continue
        data["status"] = "approved"
        data["review"] = {"reviewed_by": REVIEWER, "reviewed_at": DATE, "method": METHOD_ID}
        _write(path, data, raw)
        done.append({"kind": "deck", "id": data["id"], "version": data["version"],
                     "cards": len(data["cards"]), "file": str(path.relative_to(ROOT))})

    for path, key, id_key in ((base / "writing" / "issue_prompts.json", "prompts", "prompt_id"),
                              (base / "tutor" / "skill_playbooks.json", "playbooks", "skill_id")):
        if not path.exists():
            continue
        raw = path.read_text(encoding="utf-8")
        data = json.loads(raw)
        changed = False
        for entry in data[key]:
            if entry.get("status") == "draft":
                _stamp(entry)
                changed = True
                done.append({"kind": key[:-1], "id": entry[id_key], "version": entry.get("version", 1),
                             "file": str(path.relative_to(ROOT))})
        if changed:
            _write(path, data, raw)
    return done


def main() -> None:
    total = 0
    for exam in EXAMS:
        done = release(exam)
        if not done:
            print(f"{exam}: nothing left to release")  # noqa: T201
            continue
        record = ROOT / "content" / exam / "review" / f"release-{DATE}.json"
        record.parent.mkdir(parents=True, exist_ok=True)
        old = json.loads(record.read_text(encoding="utf-8"))["released"] if record.exists() else []
        record.write_text(json.dumps({
            "approval_id": f"release-{DATE}-{exam}", "reviewer": REVIEWER, "date": DATE,
            "method_id": METHOD_ID, "method": METHOD, "released": old + done,
        }, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        total += len(done)
        print(f"{exam}: released {len(done)}")  # noqa: T201
    print(f"total released: {total}")  # noqa: T201


if __name__ == "__main__":
    sys.exit(main())
