import json
import tempfile
import unittest
from pathlib import Path

from coverage_report import build_report


class CoverageReportTests(unittest.TestCase):
    def test_reports_curated_and_platform_gaps(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            lesson = root / "roadmap-lessons" / "lesson"
            lesson.mkdir(parents=True)
            (lesson / "source.json").write_text(
                json.dumps({"topic": {"id": "curated/java/spring-boot"}}),
                encoding="utf-8",
            )
            framework = root / "framework.json"
            framework.write_text(
                json.dumps({"topics": [{"id": "curated/java/spring-boot"}]}),
                encoding="utf-8",
            )
            platform = root / "platform.json"
            platform.write_text(
                json.dumps({"topics": [{"id": "platform/docker-images"}]}),
                encoding="utf-8",
            )

            report = build_report(root, {
                "frameworks": (framework, "topics"),
                "platform": (platform, "topics"),
            })

            self.assertEqual(report["frameworks"]["coverage_percent"], 100.0)
            self.assertEqual(report["platform"]["coverage_percent"], 0.0)
            self.assertEqual(
                report["platform"]["missing_topics"],
                ["platform/docker-images"],
            )


if __name__ == "__main__":
    unittest.main()
