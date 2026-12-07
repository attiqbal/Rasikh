"""WS0 wellbeing settings applied to the loop (Netherlands-style low pressure).

- Practice sessions: Rasikh suggests a break at the session guide, ends the session at the cap,
  and asks for a short break before the next one. Server time only (invariant 5).
- Quiet hours: nothing is sent to pupils between the quiet-hours start and end, school-local.
"""

from dataclasses import dataclass
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

SCHOOL_TZ = ZoneInfo("Asia/Qatar")
BREAK_MINUTES = 10  # after a capped session, the next one may start after this break


@dataclass(frozen=True)
class SessionState:
    elapsed_minutes: float
    guide_minutes: int
    cap_minutes: int
    suggest_break: bool
    must_end: bool


def session_state(started_at: datetime, now: datetime, cap_minutes: int,
                  guide_minutes: int) -> SessionState:
    guide = min(guide_minutes, cap_minutes)
    elapsed = max(0.0, (now - started_at).total_seconds() / 60)
    return SessionState(elapsed, guide, cap_minutes, elapsed >= guide, elapsed >= cap_minutes)


def break_over(capped_at: datetime | None, now: datetime) -> bool:
    return capped_at is None or now >= capped_at + timedelta(minutes=BREAK_MINUTES)


def in_quiet_hours(now: datetime, start_hour: int, end_hour: int,
                   tz: ZoneInfo = SCHOOL_TZ) -> bool:
    h = now.astimezone(tz).time()
    start, end = time(start_hour), time(end_hour)
    return h >= start or h < end if start > end else start <= h < end


def next_send_time(now: datetime, start_hour: int, end_hour: int,
                   tz: ZoneInfo = SCHOOL_TZ) -> datetime:
    """`now` if outside quiet hours, else the end of the current quiet hours."""
    if not in_quiet_hours(now, start_hour, end_hour, tz):
        return now
    local = now.astimezone(tz)
    end = local.replace(hour=end_hour, minute=0, second=0, microsecond=0)
    if end <= local:
        end += timedelta(days=1)
    return end.astimezone(now.tzinfo)
