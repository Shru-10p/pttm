import unittest
from datetime import datetime

from pttm.analytics import daily_series, hourly_distribution, parse_events, summarize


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

    def test_summary_uses_local_calendar_periods_and_legacy_lifetime(self) -> None:
        summary = summarize(self.config, self.now)

        self.assertEqual(summary["lifetime_count"], 8)
        self.assertEqual(summary["tracked_lifetime_minutes"], 100)
        self.assertEqual(summary["today"], (2, 50))
        self.assertEqual(summary["week"], (2, 50))
        self.assertEqual(summary["month"], (4, 100))

    def test_daily_series_includes_zero_days(self) -> None:
        events = parse_events(self.config["focus_session_history"])

        series = daily_series(events, self.now)

        self.assertEqual([count for _, count in series], [0, 0, 0, 0, 0, 1, 2])

    def test_hourly_distribution_has_all_hours(self) -> None:
        events = parse_events(self.config["focus_session_history"])

        distribution = hourly_distribution(events, self.now)

        self.assertEqual(len(distribution), 24)
        self.assertEqual(distribution[9], (9, 2))
        self.assertEqual(distribution[12], (12, 0))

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


if __name__ == "__main__":
    unittest.main()