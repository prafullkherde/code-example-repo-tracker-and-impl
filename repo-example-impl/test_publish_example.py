import json
import tempfile
import unittest
from pathlib import Path

import publish_example


class PublishExampleTests(unittest.TestCase):
    def test_publishes_platform_lesson_and_adds_index_heading(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            generated = root / "generated"
            generated.mkdir()
            (generated / "src").mkdir()
            (generated / "tests").mkdir()
            for relative, content in {
                "README.md": "# Platform lesson\n",
                "src/example.py": "print('ok')\n",
                "tests/__init__.py": "",
                "tests/test_example.py": "",
                "case-study.md": "# Case study\n",
                "source.json": json.dumps({
                    "language": "Python",
                    "collection": "platform-lessons",
                    "date": "2026-12-26",
                    "generated_at": "2026-12-26T13:00:00+05:30",
                    "directory": "platform-lessons/2026-12-26-13-00/platform-docker-images",
                    "lesson_title": "Docker images",
                }),
            }.items():
                target = generated / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content, encoding="utf-8")

            destination = root / "code-examples"
            destination.mkdir()
            publish_example.publish(generated, destination)

            self.assertTrue(
                (destination / "platform-lessons/2026-12-26-13-00/platform-docker-images/README.md").exists()
            )
            self.assertIn("## Platform lessons", (destination / "README.md").read_text())


if __name__ == "__main__":
    unittest.main()
