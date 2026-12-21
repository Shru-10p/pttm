from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any, TypedDict


@dataclass(frozen=True)
class FocusEvent:
    completed_at: datetime
    duration_minutes: int


class AnalyticsSummary(TypedDict):
    lifetime_minutes: int
    today_minutes: int
    week_minutes: int
    month_minutes: int
    daily_series: list[tuple[date, int]]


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


def _total_minutes(events: list[FocusEvent]) -> int:
    return sum(event.duration_minutes for event in events)


def summarize(config: dict[str, Any], now: datetime | None = None) -> AnalyticsSummary:
    """Aggregate persisted focus events into dashboard-ready statistics."""
    current = _local_now(now)
    today, week_start, month_start = _period_bounds(current)
    events = parse_events(config.get("focus_session_history", []))

    today_events = [event for event in events if event.completed_at.date() == today]
    week_events = [event for event in events if week_start <= event.completed_at.date() <= today]
    month_events = [event for event in events if month_start <= event.completed_at.date() <= today]
    return {
        "lifetime_minutes": _total_minutes(events),
        "today_minutes": _total_minutes(today_events),
        "week_minutes": _total_minutes(week_events),
        "month_minutes": _total_minutes(month_events),
        "daily_series": daily_series(events, current),
    }


def daily_series(
    events: list[FocusEvent], now: datetime | None = None, days: int = 7
) -> list[tuple[date, int]]:
    current = _local_now(now)
    if days <= 0:
        return []

    start = current.date() - timedelta(days=days - 1)
    minutes_by_day = Counter()
    for event in events:
        minutes_by_day[event.completed_at.date()] += event.duration_minutes
    series: list[tuple[date, int]] = []
    for offset in range(days):
        day = start + timedelta(days=offset)
        series.append((day, minutes_by_day[day]))
    return series


def make_event(duration_minutes: int, completed_at: datetime | None = None) -> dict[str, Any]:
    completed = completed_at or datetime.now()
    if completed.tzinfo is not None:
        completed = completed.astimezone().replace(tzinfo=None)
    return {
        "completed_at": completed.isoformat(timespec="seconds"),
        "duration_minutes": duration_minutes,
    }