from __future__ import annotations

from datetime import date

from textual.app import ComposeResult
from textual.containers import VerticalScroll
from textual.widget import Widget
from textual.widgets import Label, Static

from pttm.analytics import AnalyticsSummary, summarize


class AnalyticsTab(Widget):

    def compose(self) -> ComposeResult:
        with VerticalScroll(id="analytics-scroll"):
            yield Label("FOCUS ANALYTICS", id="analytics-title")
            yield Static(id="analytics-overview")
            yield Label("FOCUS TIME - LAST 7 DAYS", classes="analytics-section-title")
            yield Static(id="analytics-daily")

    def on_mount(self) -> None:
        self.refresh_analytics()

    def refresh_analytics(self) -> None:
        summary = summarize(self.app.config)  # type: ignore
        self.query_one("#analytics-overview", Static).update(self._overview_text(summary))
        self.query_one("#analytics-daily", Static).update(self._daily_text(summary["daily_series"]))

    @staticmethod
    def _format_minutes(minutes: int) -> str:
        hours, remaining = divmod(minutes, 60)
        if hours:
            return f"{hours}h {remaining:02d}m"
        return f"{remaining}m"

    def _overview_text(self, summary: AnalyticsSummary) -> str:
        today_minutes = summary["today_minutes"]
        week_minutes = summary["week_minutes"]
        month_minutes = summary["month_minutes"]
        return "\n".join(
            (
                "[bold #282A36 on #69FF94] Period       Focus time [/bold #282A36 on #69FF94]",
                "-----------  ----------",
                f"Lifetime     {self._format_minutes(summary['lifetime_minutes']):>10}",
                f"[bold #50FA7B]Today        {self._format_minutes(today_minutes):>10}[/bold #50FA7B]",
                f"This week    {self._format_minutes(week_minutes):>10}",
                f"This month   {self._format_minutes(month_minutes):>10}",
            )
        )

    @staticmethod
    def _colored_bar(
        minutes: int,
        segments: int,
        minutes_per_segment: int,
        minutes_per_stage: int,
        colors: tuple[str, ...] | None = None,
    ) -> str:
        minutes = max(minutes, 0)
        filled = min((minutes + minutes_per_segment - 1) // minutes_per_segment, segments)
        colors = colors or ("#50FA7B", "#8BE9FD", "#BD93F9", "#F1FA8C", "#FF5555")
        colored_segments: list[str] = []
        remaining = filled
        stage = 0

        while remaining:
            color = colors[stage % len(colors)]
            minutes_in_stage = max(minutes - stage * minutes_per_stage, 0)
            minutes_in_stage = min(minutes_in_stage, minutes_per_stage)
            stage_segments = (
                minutes_in_stage + minutes_per_segment - 1
            ) // minutes_per_segment
            stage_segments = min(stage_segments, remaining)
            if stage_segments:
                colored_segments.append(f"[bold {color}]{'|' * stage_segments}[/bold {color}]")
                remaining -= stage_segments
            stage += 1

        return "".join(colored_segments) + " " * (segments - filled)

    @staticmethod
    def _day_bar(minutes: int, segments: int = 50) -> str:
        return AnalyticsTab._colored_bar(
            minutes,
            segments,
            minutes_per_segment=5,
            minutes_per_stage=20,
            colors=("#50FA7B", "#8BE9FD", "#BD93F9", "#F1FA8C", "#FF5555"),
        )


    def _daily_text(self, series: list[tuple[date, int]]) -> str:
        return "\n".join(
            f"{day.strftime('%a %d')}: \\[{self._day_bar(minutes)}] {self._format_minutes(minutes)}"
            for day, minutes in series
        )