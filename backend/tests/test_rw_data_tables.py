# ruff: noqa: E501
"""The generated data-table items: re-check every option against the table printed in the stimulus.

The generator already checks claims against its own numbers. This test parses the table and the sentence back out of
the item text, so it does not trust the generator: exactly the keyed option must be true and the other three false.
"""
import json
import re
from pathlib import Path

ITEMS_FILE = Path(__file__).resolve().parents[2] / "content/sat/items/rw-candidate-information-and-ideas.json"
GENERATED = [
    it for it in json.loads(ITEMS_FILE.read_text())["items"]
    if it["skill_id"] == "RW-IAI-03" and 101 <= int(it["question_id"].rsplit("-", 1)[1]) <= 200
]


def parse(stimulus: str) -> tuple[list[str], list[list[str]]]:
    rows = [[c.strip() for c in line.strip("| ").split(" | ")] for line in stimulus.splitlines() if line.startswith("|")]
    return rows[0], rows[1:]


def num(x: str) -> int:
    return int(x)


def holds(claim: str, head: list[str], rows: list[list[str]]) -> bool:
    val = {r[0]: [num(c) for c in r[1:]] for r in rows}
    if m := re.match(r"(.+) and (.+) had the same .+, at (\d+)", claim):
        return val[m[1]][0] == val[m[2]][0] == num(m[3])
    if m := re.match(r"(.+) had the (highest|lowest) .+, at (\d+)", claim):
        col = [v[0] for v in val.values()]
        target = max(col) if m[2] == "highest" else min(col)
        return val[m[1]][0] == num(m[3]) == target
    if m := re.match(r"the .+ for (.+) was (\d+)[^ ]* ?\w* higher than for (.+)\.", claim):
        return val[m[1]][0] - val[m[3]][0] == num(m[2])
    if m := re.match(r"the .+ rose in every period shown, with the largest increase between (\d+) and (\d+)", claim):
        years = [r[0] for r in rows]
        v = [num(r[1]) for r in rows]
        d = [v[i + 1] - v[i] for i in range(len(v) - 1)]
        i = years.index(m[1])
        return all(x > 0 for x in d) and years[i + 1] == m[2] and d[i] == max(d)
    if m := re.match(r"the .+ fell between (\d+) and (\d+) and rose in the other periods", claim):
        years = [r[0] for r in rows]
        v = [num(r[1]) for r in rows]
        i = years.index(m[1])
        return years[i + 1] == m[2] and v[i + 1] < v[i] and all(v[j + 1] > v[j] for j in range(len(v) - 1) if j != i)
    if re.match(r"the .+ rose in every period shown\.", claim):
        v = [num(r[1]) for r in rows]
        return all(v[i + 1] > v[i] for i in range(len(v) - 1))
    if m := re.match(r"the .+ was higher for (.+) than for (.+) for every \w+ except (.+)\.", claim):
        cols = {h.lower(): i for i, h in enumerate(head[1:])}
        hi_i = next(i for k, i in cols.items() if m[1].endswith(k))
        lo_i = next(i for k, i in cols.items() if m[2].endswith(k))
        losers = [r[0] for r in rows if num(r[1 + hi_i]) <= num(r[1 + lo_i])]
        return losers == [m[3]]
    if m := re.match(r"(.+) accounted for (\d+) percent of the (\d+) ", claim):
        return val[m[1]][0] * 100 == num(m[2]) * num(m[3]) and sum(v[0] for v in val.values()) == num(m[3])
    if m := re.match(r"the .+ for (.+) first exceeded the .+ for (.+) in (\d+)\.", claim):
        a, b = head[1:].index(m[1]), head[1:].index(m[2])
        first = next(r[0] for r in rows if num(r[1 + a]) > num(r[1 + b]))
        return first == m[3]
    if m := re.match(r"the .+ for (.+) exceeded the .+ for (.+) in (\d+) and stayed above it\.", claim):
        a, b = head[1:].index(m[1]), head[1:].index(m[2])
        return all(num(r[1 + a]) > num(r[1 + b]) for r in rows)
    raise AssertionError(f"unrecognised claim: {claim}")


def test_thirty_generated_items_exist() -> None:
    assert len(GENERATED) == 30


def test_exactly_the_keyed_option_is_supported_by_the_printed_table() -> None:
    for it in GENERATED:
        head, rows = parse(it["stimulus"])
        truth = {o[0]: holds(o[3:], head, rows) for o in it["options"]}
        assert [k for k, v in truth.items() if v] == [it["correct_answer"]], (it["question_id"], truth)
