from __future__ import annotations

from datetime import date

from textual.app import ComposeResult
from textual.containers import VerticalScroll
from textual.widget import Widget
from textual.widgets import Label, Static

from pttm.analytics import summarize


class AnalyticsTab(Widget):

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
        today_color = "#56c596" if today_count > 0 else "#205072"
        return "\n".join(
            (
                "Period       Pomodoros  Focus time",
                "-----------  ---------  ----------",
                f"Lifetime     {summary['lifetime_count']:>9}  {self._format_minutes(summary['tracked_lifetime_minutes']):>10}", # type: ignore
                f"[bold {today_color}]Today        {today_count:>9}  {self._format_minutes(today_minutes):>10}[/bold {today_color}]",
                f"This week    {week_count:>9}  {self._format_minutes(week_minutes):>10}",
                f"This month   {month_count:>9}  {self._format_minutes(month_minutes):>10}",
            )
        )

    @staticmethod
    def _colored_bar(
        count: int,
        segments: int,
        segments_per_session: int,
        sessions_per_stage: int,
        colors: tuple[str, ...] | None = None,
    ) -> str:
        count = max(count, 0)
        filled = min(segments_per_session * count, segments)
        colors = colors or ("#205072", "#329d9c", "#56c596", "#7be495", "#cff4d2")
        colored_segments: list[str] = []
        remaining = filled

        for stage, color in enumerate(colors):
            sessions_in_stage = max(count - stage * sessions_per_stage, 0)
            if stage < len(colors) - 1:
                sessions_in_stage = min(sessions_in_stage, sessions_per_stage)
            stage_segments = sessions_in_stage * segments_per_session
            stage_segments = min(stage_segments, remaining)
            if stage_segments:
                colored_segments.append(f"[bold {color}]{'|' * stage_segments}[/bold {color}]")
                remaining -= stage_segments

        return "".join(colored_segments) + " " * (segments - filled)

    @staticmethod
    def _day_bar(count: int, segments: int = 50) -> str:
        return AnalyticsTab._colored_bar(count, segments, segments_per_session=5, sessions_per_stage=2)

    @staticmethod
    def _hour_bar(count: int, segments: int = 48) -> str:
        return AnalyticsTab._colored_bar(
            count,
            segments,
            segments_per_session=16,
            sessions_per_stage=1,
            colors=("#205072", "#56c596", "#cff4d2"),
        )

    def _daily_text(self, series: list[tuple[date, int]]) -> str:
        return "\n".join(
            f"{day.strftime('%a %d')}: \\[{self._day_bar(count)}] {count}"
            for day, count in series
        )

    def _hourly_text(self, distribution: list[tuple[int, int]]) -> str:
        return "\n".join(
            f"{hour:02d}:00: \\[{self._hour_bar(count)}] {count}"
            for hour, count in distribution
        )