import unittest
from datetime import datetime

from pttm.analytics import daily_series, parse_events, summarize
from pttm.widgets.analytics_tab import AnalyticsTab


class AnalyticsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.now = datetime(2026, 10, 19, 15, 30)
        self.config = {
            "analytics_legacy_total": 4,
            "focus_session_history": [
                {"completed_at": "2026-10-19T09:00:00", "duration_minutes": 25},
                {"completed_at": "2026-10-19T09:45:00", "duration_minutes": 25},
                {"completed_at": "2026-10-18T12:00:00", "duration_minutes": 30},
                {"completed_at": "2026-10-01T12:00:00", "duration_minutes": 20},
            ],
        }

    def test_summary_uses_local_calendar_periods_and_focus_minutes(self) -> None:
        summary = summarize(self.config, self.now)

        self.assertEqual(summary["lifetime_minutes"], 100)
        self.assertEqual(summary["today_minutes"], 50)
        self.assertEqual(summary["week_minutes"], 50)
        self.assertEqual(summary["month_minutes"], 100)

    def test_daily_series_includes_zero_days(self) -> None:
        events = parse_events(self.config["focus_session_history"])

        series = daily_series(events, self.now)

        self.assertEqual([minutes for _, minutes in series], [0, 0, 0, 0, 0, 30, 50])

    def test_malformed_events_are_ignored(self) -> None:
        events = parse_events(
            [
                {"completed_at": "not-a-date", "duration_minutes": 25},
                {"completed_at": "2026-10-19T09:00:00", "duration_minutes": 0},
                "invalid",
                {"completed_at": "2026-10-19T09:00:00", "duration_minutes": 25},
            ]
        )

        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].duration_minutes, 25)

    def test_colored_bar_cycles_colors_after_using_each_once(self) -> None:
        bar = AnalyticsTab._colored_bar(
            minutes=180,
            segments=50,
            minutes_per_segment=5,
            minutes_per_stage=30,
        )

        self.assertEqual(bar.count("[bold #50FA7B]"), 2)
        self.assertEqual(bar.count("|"), 36)


if __name__ == "__main__":
    unittest.main()