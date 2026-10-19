from __future__ import annotations

from datetime import date

from textual.app import ComposeResult
from textual.containers import VerticalScroll
from textual.widget import Widget
from textual.widgets import Label, Static

from pttm.analytics import summarize


class AnalyticsTab(Widget):
    """Terminal-only summary of completed focus sessions."""

    def compose(self) -> ComposeResult:
        with VerticalScroll(id="analytics-scroll"):
            yield Label("FOCUS ANALYTICS", id="analytics-title")
            yield Static(id="analytics-overview")
            yield Label("LAST 7 DAYS", classes="analytics-section-title")
            yield Static(id="analytics-daily")
            yield Label("TODAY", classes="analytics-section-title")
            yield Static(id="analytics-hourly")

    def on_mount(self) -> None:
        self.refresh_analytics()

    def refresh_analytics(self) -> None:
        summary = summarize(self.app.config)  # type: ignore
        self.query_one("#analytics-overview", Static).update(self._overview_text(summary))
        self.query_one("#analytics-daily", Static).update(self._daily_text(summary["daily_series"]))
        self.query_one("#analytics-hourly", Static).update(
            self._hourly_text(summary["hourly_distribution"])
        )

    @staticmethod
    def _format_minutes(minutes: int) -> str:
        hours, remaining = divmod(minutes, 60)
        if hours:
            return f"{hours}h {remaining:02d}m"
        return f"{remaining}m"

    def _overview_text(self, summary: dict[str, object]) -> str:
        today_count, today_minutes = summary["today"]  # type: ignore
        week_count, week_minutes = summary["week"]  # type: ignore
        month_count, month_minutes = summary["month"]  # type: ignore
        return "\n".join(
            (
                "Period       Pomodoros  Focus time",
                "-----------  ---------  ----------",
                f"Lifetime     {summary['lifetime_count']:>9}  {self._format_minutes(summary['tracked_lifetime_minutes']):>10}", # type: ignore
                f"Today        {today_count:>9}  {self._format_minutes(today_minutes):>10}",
                f"This week    {week_count:>9}  {self._format_minutes(week_minutes):>10}",
                f"This month   {month_count:>9}  {self._format_minutes(month_minutes):>10}",
            )
        )

    @staticmethod
    def _bar(count: int, segments: int = 45) -> str:
        filled = min(3*max(count, 0), segments)
        return "|" * filled + " " * (segments - filled)

    def _daily_text(self, series: list[tuple[date, int]]) -> str:
        return "\n".join(
            f"{day.strftime('%a %d')}: [{self._bar(count)}] {count}"
            for day, count in series
        )

    def _hourly_text(self, distribution: list[tuple[int, int]]) -> str:
        return "\n".join(
            f"{hour:02d}:00: [{self._bar(count)}] {count}"
            for hour, count in distribution
        )