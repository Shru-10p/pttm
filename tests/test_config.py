import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from pttm.config import load_config


class ConfigMigrationTests(unittest.TestCase):
    def test_legacy_count_becomes_baseline_without_date_history(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            path.write_text(json.dumps({"completed_focus_sessions": 16, "settings": {}, "tasks": []}))

            with patch("pttm.config.CONFIG_FILE", str(path)):
                config = load_config()

        self.assertEqual(config["analytics_legacy_total"], 16)
        self.assertEqual(config["focus_session_history"], [])


if __name__ == "__main__":
    unittest.main()