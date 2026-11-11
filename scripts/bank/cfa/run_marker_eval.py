"""Build marker packets for Claude models and evaluate their recorded replies against the gates.

  uv run python ../scripts/bank/cfa/run_marker_eval.py packet OUT_DIR
  uv run python ../scripts/bank/cfa/run_marker_eval.py evaluate REPLIES.json [REPLIES2.json ...]

REPLIES.json maps case_id -> {"judgements": [...]} as returned by the model for that case. With
several files, each file is one independent marker and disagreements follow the module's rule
(the lower mark is taken and flagged).
"""

import json
import sys
from collections.abc import Sequence
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "backend"))

from app.modules.essay_marking.evaluation import Gates, GoldCase, evaluate  # noqa: E402
from app.modules.essay_marking.llm_marker import SYSTEM, build_user_prompt, parse_reply  # noqa: E402
from app.modules.essay_marking.models import Judgement, Rubric, RubricPoint  # noqa: E402

ESSAYS = Path(__file__).resolve().parents[3] / "content" / "cfa-l3" / "essays" / "essays.json"


def load():
    return json.loads(ESSAYS.read_text(encoding="utf-8"))["essays"]


def rubric_of(e: dict) -> Rubric:
    pts = [RubricPoint(**p) for p in e["rubric"]]
    return Rubric(rubric_id=e["essay_id"], command_word=e["command_word"], points=pts,
                  group_limits=e.get("group_limits", {}))


class Recorded:
    def __init__(self, name: str, replies: dict) -> None:
        self.version = f"recorded:{name}"
        self.replies = replies
        self.current = ""

    def judge(self, rubric: Rubric, points: Sequence[RubricPoint], answer: str) -> list[Judgement]:
        for case_id, reply in self.replies.items():
            if case_id in self.lookup and self.lookup[case_id] == (rubric.rubric_id, answer):
                return parse_reply(json.dumps(reply), points)
        return []

    lookup: dict = {}


def packet(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    cases = []
    for e in load():
        r = rubric_of(e)
        concept = [p for p in r.points if p.kind == "concept"]
        for g in e["gold"]:
            cases.append({"case_id": g["case_id"], "prompt": build_user_prompt(r, concept, g["answer"])})
    (out / "system.txt").write_text(SYSTEM, encoding="utf-8")
    (out / "cases.json").write_text(json.dumps(cases, indent=1), encoding="utf-8")
    print(len(cases), "cases ->", out)


def evaluate_files(files: list[str]) -> None:
    replies = [json.loads(Path(f).read_text()) for f in files]
    markers = []
    lookup = {}
    for e in load():
        for g in e["gold"]:
            lookup[g["case_id"]] = (e["essay_id"], g["answer"])
    for f, rep in zip(files, replies, strict=True):
        m = Recorded(Path(f).stem, rep)
        m.lookup = lookup
        markers.append(m)
    total_ok = True
    for e in load():
        r = rubric_of(e)
        cases = [GoldCase(**g) for g in e["gold"]]
        report = evaluate(r, cases, markers, repeats=1)
        ok = report.passes(Gates())
        total_ok &= ok
        print(f"{e['essay_id']}: cases={report.cases} points={report.point_agreement:.3f} "
              f"exact={report.exact_total:.3f} within1={report.within_one:.3f} kappa={report.kappa:.3f} "
              f"bias={report.bias:+.3f} adv_wins={report.adversarial_wins} "
              f"-> {'PASS' if ok else 'FAIL ' + ', '.join(report.gate_failures)}")
        for line in report.failures[:10]:
            print("   ", line)
    print("ALL PASS" if total_ok else "SOME FAIL (stability not measured: one run per marker)")


def stability(a: str, b: str) -> None:
    """Share of cases where two runs of the same marker award exactly the same points."""
    ra, rb = json.loads(Path(a).read_text()), json.loads(Path(b).read_text())

    def awarded(r: dict) -> set[str]:
        return {j["point_id"] for j in r["judgements"] if j["awarded"] and not j.get("contradicted")}

    same = sum(1 for k in ra if awarded(ra[k]) == awarded(rb.get(k, {"judgements": []})))
    print(f"stability: {same}/{len(ra)} = {same / len(ra):.3f} (gate 0.97)")


if __name__ == "__main__":
    if sys.argv[1] == "stability":
        stability(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == "packet":
        packet(Path(sys.argv[2]))
    else:
        evaluate_files(sys.argv[2:])
