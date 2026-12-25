import json
import tempfile
import unittest
from pathlib import Path

from coverage_report import build_report


class CoverageReportTests(unittest.TestCase):
    def test_reports_published_topics_and_missing_topics(self):
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory)
            lesson = destination / "ui-lessons" / "angular" / "lesson"
            lesson.mkdir(parents=True)
            (lesson / "source.json").write_text(
                json.dumps({"topic": {"id": "angular/signals"}}),
                encoding="utf-8",
            )
            catalog = destination / "ui.json"
            catalog.write_text(
                json.dumps(
                    {
                        "lessons": [
                            {"id": "angular/signals"},
                            {"id": "react/reactivity"},
                        ]
                    }
                ),
                encoding="utf-8",
            )

            report = build_report(destination, {"ui": catalog})

            self.assertEqual(report["ui"]["catalog_size"], 2)
            self.assertEqual(report["ui"]["covered"], 1)
            self.assertEqual(report["ui"]["coverage_percent"], 50.0)
            self.assertEqual(report["ui"]["missing_topics"], ["react/reactivity"])


if __name__ == "__main__":
    unittest.main()
