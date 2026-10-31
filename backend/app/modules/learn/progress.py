"""Streaks and the daily goal, computed on the server from the student's own practice answers.

A "day" is the student's local calendar day (their time zone comes from the browser). A streak is
the number of consecutive active days ending today, or ending yesterday while today is still
open, so a streak only breaks once a whole day has passed without an answer. Nothing here touches
scoring; it is motivation only. Method: `streak-v1`.
"""

from datetime import date, datetime, timedelta

STREAK_VERSION = "streak-v1"
DAILY_GOAL = 10
WINDOW_DAYS = 400


def streak(active: set[date], today: date) -> tuple[int, int]:
    """(current, best) streak lengths in days."""
    day = today if today in active else today - timedelta(days=1)
    current = 0
    while day in active:
        current += 1
        day -= timedelta(days=1)
    best = run = 0
    prev: date | None = None
    for d in sorted(active):
        run = run + 1 if prev is not None and d - prev == timedelta(days=1) else 1
        best = max(best, run)
        prev = d
    return current, max(best, current)


def summary(per_day: dict[date, int], now_local: datetime) -> dict[str, object]:
    today = now_local.date()
    active = {d for d, n in per_day.items() if n > 0}
    current, best = streak(active, today)
    week = [{"date": (today - timedelta(days=i)).isoformat(),
             "active": (today - timedelta(days=i)) in active} for i in range(6, -1, -1)]
    return {"streak_version": STREAK_VERSION,
            "streak": {"current": current, "best": best, "active_today": today in active},
            "today": {"answered": per_day.get(today, 0), "goal": DAILY_GOAL},
            "week": week}
