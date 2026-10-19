from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any


@dataclass(frozen=True)
class FocusEvent:
    completed_at: datetime
    duration_minutes: int


def parse_events(history: Any) -> list[FocusEvent]:
    """Return valid focus events, ignoring malformed persisted entries."""
    if not isinstance(history, list):
        return []

    events: list[FocusEvent] = []
    for item in history:
        if not isinstance(item, dict):
            continue

        timestamp = item.get("completed_at")
        duration = item.get("duration_minutes")
        if not isinstance(timestamp, str) or isinstance(duration, bool):
            continue

        try:
            completed_at = datetime.fromisoformat(timestamp)
            duration_minutes = int(duration) #type:ignore
        except (TypeError, ValueError):
            continue

        if duration_minutes <= 0:
            continue
        if completed_at.tzinfo is not None:
            completed_at = completed_at.astimezone().replace(tzinfo=None)
        events.append(FocusEvent(completed_at, duration_minutes))

    return events


def _local_now(now: datetime | None) -> datetime:
    current = now or datetime.now()
    if current.tzinfo is not None:
        return current.astimezone().replace(tzinfo=None)
    return current


def _period_bounds(current: datetime) -> tuple[date, date, date]:
    today = current.date()
    week_start = today - timedelta(days=today.weekday())
    month_start = today.replace(day=1)
    return today, week_start, month_start


def _count_and_minutes(events: list[FocusEvent]) -> tuple[int, int]:
    return len(events), sum(event.duration_minutes for event in events)


def summarize(config: dict[str, Any], now: datetime | None = None) -> dict[str, Any]:
    """Aggregate persisted focus events into dashboard-ready statistics."""
    current = _local_now(now)
    today, week_start, month_start = _period_bounds(current)
    events = parse_events(config.get("focus_session_history", []))

    today_events = [event for event in events if event.completed_at.date() == today]
    week_events = [event for event in events if week_start <= event.completed_at.date() <= today]
    month_events = [event for event in events if month_start <= event.completed_at.date() <= today]
    legacy_total = config.get("analytics_legacy_total", 0)
    if isinstance(legacy_total, bool):
        legacy_total = 0
    try:
        legacy_total = max(0, int(legacy_total))
    except (TypeError, ValueError):
        legacy_total = 0

    return {
        "lifetime_count": legacy_total + len(events),
        "tracked_lifetime_minutes": sum(event.duration_minutes for event in events),
        "today": _count_and_minutes(today_events),
        "week": _count_and_minutes(week_events),
        "month": _count_and_minutes(month_events),
        "daily_series": daily_series(events, current),
        "hourly_distribution": hourly_distribution(events, current),
    }


def daily_series(
    events: list[FocusEvent], now: datetime | None = None, days: int = 7
) -> list[tuple[date, int]]:
    current = _local_now(now)
    if days <= 0:
        return []

    start = current.date() - timedelta(days=days - 1)
    counts = Counter(event.completed_at.date() for event in events)
    return [(start + timedelta(days=offset), counts[start + timedelta(days=offset)]) for offset in range(days)]


def hourly_distribution(
    events: list[FocusEvent], now: datetime | None = None
) -> list[tuple[int, int]]:
    current = _local_now(now)
    counts = Counter(event.completed_at.hour for event in events if event.completed_at.date() == current.date())
    return [(hour, counts[hour]) for hour in range(24)]


def make_event(duration_minutes: int, completed_at: datetime | None = None) -> dict[str, Any]:
    completed = completed_at or datetime.now()
    if completed.tzinfo is not None:
        completed = completed.astimezone().replace(tzinfo=None)
    return {
        "completed_at": completed.isoformat(timespec="seconds"),
        "duration_minutes": duration_minutes,
    }