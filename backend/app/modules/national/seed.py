"""Seed the national demo with SYNTHETIC data (fictional schools, generated results).

    uv run python -m app.modules.national.seed [--seed 1]

Imports the 2018 MoEHE Arabic standards first if they are missing, so the demo's standard
codes and titles are real while every figure is generated. Safe to run twice.
"""

import argparse
from datetime import UTC, datetime
from pathlib import Path

from app.modules.curriculum.exams import CONTENT
from app.modules.national.ports import DefaultSettings, NoDirectory
from app.modules.national.service import DEMO_FRAMEWORK, NationalService
from app.modules.standards.importer import import_file
from app.modules.standards.service import SqlStandardsService


def run(seed: int = 1) -> list[str]:  # pragma: no cover - thin wrapper, used by the demo seeds
    """Make the synthetic releases and return one line about each."""
    import app.models  # noqa: F401  (every table, so foreign keys resolve)
    from app.db import make_engine, session_scope

    with session_scope(make_engine()) as db:
        if SqlStandardsService(db).framework(DEMO_FRAMEWORK) is None:
            import_file(db, Path(CONTENT) / "standards" / f"{DEMO_FRAMEWORK}.json")
        releases = NationalService(db, NoDirectory(), DefaultSettings()).seed_demo(
            datetime.now(UTC), seed=seed)
        return [f"synthetic release {r.id}: {r.period_name_en} ({r.schools_included} schools)"
                for r in releases]


def main() -> None:  # pragma: no cover - thin CLI
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args()
    for line in run(args.seed):
        print(line)


if __name__ == "__main__":  # pragma: no cover
    main()
