"""Rasikh migration series (red-team C4): one head, r-numbered files on the rasikh branch,
and every number reserved in docs/architecture/RASIKH_MIGRATIONS.md.

Reads the revision headers statically: some older migrations call `op` at import time, so they
cannot be loaded outside a migration run. No database needed."""

import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VERSIONS = ROOT / "backend/migrations/versions"
DOC = ROOT / "docs/architecture/RASIKH_MIGRATIONS.md"


def _graph() -> dict[str, tuple[str, ...]]:
    """revision -> its down revisions."""
    out: dict[str, tuple[str, ...]] = {}
    for f in VERSIONS.glob("*.py"):
        values: dict[str, object] = {}
        for node in ast.parse(f.read_text()).body:
            if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
                name = node.targets[0].id
                if name in ("revision", "down_revision", "branch_labels"):
                    values[name] = ast.literal_eval(node.value)
        rev, down = values["revision"], values.get("down_revision")
        assert isinstance(rev, str), f
        out[rev] = () if down is None else (down,) if isinstance(down, str) else tuple(down)  # type: ignore[arg-type]
    return out


def _ancestors(graph: dict[str, tuple[str, ...]], rev: str) -> set[str]:
    seen: set[str] = set()
    stack = [rev]
    while stack:
        for d in graph[stack.pop()]:
            if d not in seen:
                seen.add(d)
                stack.append(d)
    return seen


def test_single_head() -> None:
    graph = _graph()
    referenced = {d for downs in graph.values() for d in downs}
    heads = sorted(set(graph) - referenced)
    assert len(heads) == 1, (
        f"more than one migration head: {heads}. Fix your own down_revision to chain on the "
        "latest Rasikh revision; never renumber another thread's file.")
    for downs in graph.values():
        for d in downs:
            assert d in graph, f"down_revision {d} does not exist"


def test_rasikh_revisions_are_r_numbered_and_descend_from_base() -> None:
    graph = _graph()
    assert graph["r0000"] == ("0030",)
    for rev in graph:
        if rev.startswith("r"):
            assert re.fullmatch(r"r\d{4}", rev), rev
            assert rev == "r0000" or "r0000" in _ancestors(graph, rev), rev


def test_every_rasikh_revision_is_reserved_in_the_doc() -> None:
    reserved = set(re.findall(r"^\| (r\d{4}) \|", DOC.read_text(), flags=re.M))
    assert {f"r{n:04d}" for n in range(8)} <= reserved
    for rev in _graph():
        if rev.startswith("r"):
            assert rev in reserved, f"{rev} is not reserved in {DOC.name}"
