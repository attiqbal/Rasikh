"""When a message or notification may reach someone (quiet-v1). Pure functions of server time.

Rules:
- Quiet hours run from `start` to `end` school-local time (they wrap past midnight).
- With `weekend` on, Friday and Saturday are quiet all day: held items arrive on Sunday at `end`.
- Urgent items (closure and safety only) are never held.
- Digest slots: daily digests go at DIGEST_HOUR on the next school day; weekly digests on the
  next Thursday at DIGEST_HOUR. A slot inside quiet time moves to the next allowed moment.
"""

from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

METHOD_VERSION = "quiet-v1"
SCHOOL_TZ = ZoneInfo("Asia/Qatar")
WEEKEND = (4, 5)  # Friday, Saturday (Monday = 0)
DIGEST_HOUR = 16  # after school
THURSDAY = 3
WEEKDAY_NAMES = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")


def _in_hours(t: time, start: int, end: int) -> bool:
    s, e = time(start), time(end)
    return t >= s or t < e if s > e else s <= t < e


def is_quiet(now: datetime, start: int, end: int, weekend: bool,
             tz: ZoneInfo = SCHOOL_TZ) -> bool:
    local = now.astimezone(tz)
    if weekend and local.weekday() in WEEKEND:
        return True
    return _in_hours(local.time(), start, end)


def next_allowed(now: datetime, start: int, end: int, weekend: bool,
                 tz: ZoneInfo = SCHOOL_TZ) -> datetime:
    """`now` when it is not quiet, else the first moment quiet time ends."""
    if not is_quiet(now, start, end, weekend, tz):
        return now
    local = now.astimezone(tz)
    candidate = local.replace(hour=end, minute=0, second=0, microsecond=0)
    if candidate <= local:
        candidate += timedelta(days=1)
    for _ in range(8):  # at most a weekend plus one night
        if not is_quiet(candidate, start, end, weekend, tz):
            return candidate.astimezone(now.tzinfo)
        candidate += timedelta(days=1)
    raise ValueError("quiet hours never end")  # pragma: no cover - settings ranges prevent it


def digest_slot(now: datetime, period: str, start: int, end: int, weekend: bool,
                tz: ZoneInfo = SCHOOL_TZ) -> datetime:
    """When a routine item created at `now` goes out in its digest."""
    local = now.astimezone(tz)
    day = local.date()
    if period == "daily":
        slot = datetime.combine(day, time(DIGEST_HOUR), tz)
        if slot <= local:
            slot += timedelta(days=1)
        while weekend and slot.weekday() in WEEKEND:
            slot += timedelta(days=1)
    elif period == "weekly":
        ahead = (THURSDAY - local.weekday()) % 7
        slot = datetime.combine(day + timedelta(days=ahead), time(DIGEST_HOUR), tz)
        if slot <= local:
            slot += timedelta(days=7)
    else:
        raise ValueError(f"unknown digest period {period}")
    return next_allowed(slot, start, end, weekend, tz).astimezone(now.tzinfo)


def week_start(now: datetime, tz: ZoneInfo = SCHOOL_TZ) -> date:
    """The Sunday that starts the Qatar school week containing `now`."""
    local = now.astimezone(tz).date()
    return local - timedelta(days=(local.weekday() + 1) % 7)


def send_day_reached(now: datetime, week: date, send_day: str, tz: ZoneInfo = SCHOOL_TZ) -> bool:
    """True from the start of `send_day` in the school week that starts on `week` (a Sunday)."""
    offset = (WEEKDAY_NAMES.index(send_day) + 1) % 7  # days after Sunday
    return now.astimezone(tz).date() >= week + timedelta(days=offset)
