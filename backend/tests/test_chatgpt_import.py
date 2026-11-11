"""ChatGPT replies are found by their marker line, whatever file they are pasted into."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "review"))
from chatgpt_export import CHECK_COLUMNS, SOLVE_COLUMNS  # noqa: E402
from chatgpt_import import collect, matches_key, parse_rows  # noqa: E402

PASTE = f"""Sure, here are my answers.
EXAMUTOR gmat batch-002 solve
```csv
{SOLVE_COLUMNS}
GM-1,C,3,fine, no issues
```
(cut off) continuing:
```
GM-2,B,2,
```
EXAMUTOR gre batch-002 solve
```
{SOLVE_COLUMNS}
GR-1,A,1,
```
EXAMUTOR gmat batch-002 check
```
{CHECK_COLUMNS.replace(",", ", ")}
GM-1,Y,Y,Y,N,Y,Y,Y,5,fix,key is longest,shorten it
```
"""


def test_markers_route_replies_and_join_continuations(tmp_path: Path) -> None:
    (tmp_path / "results").mkdir()
    upload = tmp_path / "upload-no-extension"
    upload.write_text(PASTE)
    found = collect(tmp_path, "gmat", [upload])
    assert set(found) == {("batch-002", "solve"), ("batch-002", "check")}
    solves = parse_rows(found[("batch-002", "solve")], SOLVE_COLUMNS, "t")
    assert solves["GM-1"]["note"] == "fine, no issues"  # stray comma kept in the last column
    assert solves["GM-2"]["answer"] == "B"
    checks = parse_rows(found[("batch-002", "check")], CHECK_COLUMNS, "t")
    assert checks["GM-1"]["no_cueing"] == "N"


def test_old_file_names_still_work(tmp_path: Path) -> None:
    (tmp_path / "results").mkdir()
    (tmp_path / "results" / "batch-001-solve.csv").write_text(f"{SOLVE_COLUMNS}\nQ1,A,3,\n")
    assert ("batch-001", "solve") in collect(tmp_path, "sat", [])


def test_letter_answers_in_any_separator() -> None:
    item = {"answer_type": "table_analysis", "correct_answer": "Y|N|Y"}
    assert matches_key(item, "Y N Y") and matches_key(item, "YNY")
    ms = {"answer_type": "multi_select", "correct_answer": "C,F"}
    assert matches_key(ms, "F C") and not matches_key(ms, "C")
