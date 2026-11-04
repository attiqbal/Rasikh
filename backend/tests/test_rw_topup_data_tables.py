# ruff: noqa: E501
"""Batch 5 and batch 11 data-table items (RW-IAI-03, ids 0201 to 0399): re-check every option against the printed table.

Like test_rw_data_tables.py, this parses the table and each option back out of the item text, so it does not trust the
generator. For each item exactly the keyed option must be both true and on point: it supports the hypothesis, weakens
the claim, gives a true exception for the example, or states a true highest share.
"""
import json
import re
from pathlib import Path

ITEMS_FILE = Path(__file__).resolve().parents[2] / "content/sat/items/rw-candidate-information-and-ideas.json"
BATCH5 = [
    it for it in json.loads(ITEMS_FILE.read_text())["items"]
    if it["skill_id"] == "RW-IAI-03" and 201 <= int(it["question_id"].rsplit("-", 1)[1]) <= 399
]
LOWER_IS_BETTER = {("Old shoes", "New shoes"), ("Cool water", "Warm water")}


def parse(stimulus: str) -> tuple[list[str], dict[str, list[int]]]:
    lines = [[c.strip() for c in ln.strip("| ").split(" | ")] for ln in stimulus.splitlines() if ln.startswith("|")]
    return lines[0], {r[0].lower(): [int(x) for x in r[1:]] for r in lines[1:]}


def rise(v: list[int]) -> int:
    return v[1] - v[0]


def on_point(it: dict, text: str) -> bool:
    """True when the option is accurate and does the job the stem asks for."""
    head, val = parse(it["stimulus"])
    stem = it["stem"]
    if "hypothesis" in stem:
        hyp = re.search(r"more for (.+) than for (.+)\.\n", it["stimulus"])
        assert hyp, it["question_id"]
        a, b = hyp[1].lower(), hyp[2].lower()
        if m := re.match(r"The .+ for (.+) rose from (\d+) to (\d+), while for (.+) it rose from (\d+) to (\d+)\.$", text):
            x, y = m[1].lower(), m[4].lower()
            true = val[x] == [int(m[2]), int(m[3])] and val[y] == [int(m[5]), int(m[6])]
            return true and (x, y) == (a, b) and rise(val[x]) > rise(val[y]) > 0
        if m := re.match(r"The .+ for (.+) rose by more than the .+ for (.+) did, going from (\d+) to (\d+)\.$", text):
            x, y = m[1].lower(), m[2].lower()
            true = rise(val[x]) > rise(val[y]) and val[x] == [int(m[3]), int(m[4])]
            return true and (x, y) == (a, b)
        if m := re.match(r"The .+ for (.+) was higher than the .+ for (.+), both with and without .+\.$", text):
            return False  # levels, not rises: says nothing about the size of the increase
        if m := re.match(r"The .+ for (.+) rose by more than the .+ for either (.+) or (.+), from (\d+) to (\d+)\.$", text):
            return False  # about a third group
        raise AssertionError(text)
    if "weaken" in stem:
        if m := re.match(r"At (.+), the .+ was (\d+) in \d+ and (\d+) in \d+\.$", text):
            v = val[m[1].lower()]
            return v == [int(m[2]), int(m[3])] and v[1] < v[0]
        if m := re.match(r"(.+) had the largest increase of any \w+, from (\d+) to (\d+)\.$", text):
            return False  # a rise fits the claim
        raise AssertionError(text)
    if "example" in stem:
        m = re.match(r"(.+?) (?:averaged|ran a lap in|lasted|took) (\d+)\D+(\d+)\D*$", text)
        assert m, text
        v = val[m[1].lower()]
        lower_better = tuple(head[1:3]) in LOWER_IS_BETTER
        better = v[1] < v[0] if lower_better else v[1] > v[0]
        return v == [int(m[2]), int(m[3])] and not better
    if "statement" in stem:
        ratio = {k: v[1] / v[0] for k, v in val.items()}
        if m := re.match(r"(.+) had the highest proportion .+\.$", text):
            return ratio[m[1].lower()] == max(ratio.values())
        if m := re.match(r"(.+) had the greatest number of .+\.$", text):
            return val[m[1].lower()][1] == max(v[1] for v in val.values())
        raise AssertionError(text)
    raise AssertionError(stem)


def test_forty_batch5_items_exist() -> None:
    assert len(BATCH5) == 54


def test_exactly_the_keyed_option_is_on_point_by_the_printed_table() -> None:
    for it in BATCH5:
        good = [o[0] for o in it["options"] if on_point(it, o[3:])]
        assert good == [it["correct_answer"]], (it["question_id"], good)
