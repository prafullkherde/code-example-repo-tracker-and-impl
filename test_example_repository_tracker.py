import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

import example_repository_tracker as tracker


CONFIG = {
    "min_stars": 100,
    "max_age_days": 90,
    "per_query": 15,
    "inspect_limit": 10,
    "min_readme_bytes": 1500,
    "max_dependencies": 15,
    "max_repository_size_kb": 20000,
    "search_pause_seconds": 0,
    "learning_levels": [{"name": "Level 1", "queries": ["topic:examples"]}],
}
TODAY = date(2026, 12, 3)
GOOD_FACTS = {"has_tests": True, "readme_bytes": 3000, "dependency_count": 2}


def repository(
    name="example/project",
    stars=1000,
    pushed_at="2026-12-01T00:00:00Z",
    size=500,
    licensed=True,
):
    return {
        "full_name": name,
        "stargazers_count": stars,
        "pushed_at": pushed_at,
        "size": size,
        "license": {"key": "mit"} if licensed else None,
        "html_url": f"https://github.com/{name}",
        "description": "A useful example.",
        "language": "Python",
    }


def entry(name, entry_type="file", size=0, download_url="https://raw.example/manifest"):
    return {
        "name": name,
        "type": entry_type,
        "size": size,
        "download_url": download_url,
    }


class QueryAndManifestTests(unittest.TestCase):
    def test_build_query_applies_cutoff_and_archived_filter(self):
        self.assertEqual(
            tracker.build_query("topic:rag", CONFIG, TODAY),
            "topic:rag stars:>100 pushed:>2026-09-04 archived:false",
        )

    def test_test_directory_detection(self):
        self.assertTrue(tracker.has_tests([entry("Tests", "dir")]))
        self.assertTrue(tracker.has_tests([entry("test_app.py")]))
        self.assertFalse(tracker.has_tests([entry("application.py")]))

    def test_maven_test_directory_detection(self):
        listing = [entry("src", "dir")]
        self.assertTrue(
            tracker.tests_present(
                "example/project",
                listing,
                fetch=lambda path: [entry("test", "dir")],
            )
        )
        self.assertFalse(
            tracker.tests_present(
                "example/project",
                listing,
                fetch=lambda path: [entry("main", "dir")],
            )
        )

    def test_readme_size(self):
        self.assertEqual(tracker.readme_size([entry("README.md", size=2000)]), 2000)
        self.assertEqual(tracker.readme_size([entry("main.py")]), 0)

    def test_dependency_counts(self):
        self.assertEqual(
            tracker.count_dependencies(
                "requirements.txt", "a\n# comment\n\nb==1\n-r other.txt"
            ),
            2,
        )
        self.assertEqual(
            tracker.count_dependencies(
                "package.json", '{"dependencies":{"a":"1","b":"2"}}'
            ),
            2,
        )
        self.assertEqual(
            tracker.count_dependencies(
                "pom.xml",
                "<project><dependencies><dependency/>"
                "<dependency/></dependencies></project>",
            ),
            2,
        )
        self.assertEqual(
            tracker.count_dependencies(
                "Cargo.toml", '[package]\nname="x"\n[dependencies]\nserde="1"\n'
            ),
            1,
        )
        go_mod = (
            "module example\nrequire (\n github.com/a/b v1.0.0\n"
            " github.com/c/d v2.0.0 // indirect\n)\n"
        )
        self.assertEqual(tracker.count_dependencies("go.mod", go_mod), 2)

    def test_invalid_manifest_is_not_reported_as_zero_dependencies(self):
        facts = tracker.manifest_dependencies(
            [entry("package.json")],
            fetch=lambda url: "not valid json",
        )
        self.assertIsNone(facts)

    def test_no_manifest_has_zero_dependencies(self):
        self.assertEqual(tracker.manifest_dependencies([entry("main.py")]), 0)


class QualityAndScoringTests(unittest.TestCase):
    def test_quality_gates(self):
        self.assertTrue(
            tracker.passes_quality_gates(repository(), GOOD_FACTS, CONFIG)
        )
        self.assertFalse(
            tracker.passes_quality_gates(
                repository(), {**GOOD_FACTS, "has_tests": False}, CONFIG
            )
        )
        self.assertFalse(
            tracker.passes_quality_gates(
                repository(licensed=False), GOOD_FACTS, CONFIG
            )
        )
        self.assertFalse(
            tracker.passes_quality_gates(
                repository(), {**GOOD_FACTS, "dependency_count": None}, CONFIG
            )
        )

    def test_score_rewards_growth_and_fewer_dependencies(self):
        baseline = tracker.score_repository(repository(), GOOD_FACTS, 0, CONFIG, TODAY)
        self.assertGreater(
            tracker.score_repository(repository(), GOOD_FACTS, 500, CONFIG, TODAY),
            baseline,
        )
        self.assertGreater(
            tracker.score_repository(
                repository(),
                {**GOOD_FACTS, "dependency_count": 0},
                0,
                CONFIG,
                TODAY,
            ),
            baseline,
        )

    def test_config_rejects_duplicate_levels(self):
        config = {**CONFIG, "learning_levels": [CONFIG["learning_levels"][0]] * 2}
        with self.assertRaises(ValueError):
            tracker.validate_config(config)


class SelectionAndReportingTests(unittest.TestCase):
    def state(self, **overrides):
        return {
            "last_seen_stars": {},
            "picked_repositories": {},
            **overrides,
        }

    def test_skips_previously_selected_repository_and_uses_star_delta(self):
        state = self.state(
            last_seen_stars={"example/next": 900},
            picked_repositories={"example/old": TODAY.isoformat()},
        )
        candidates = [
            repository("example/old", 5000),
            repository("example/next", 1000),
        ]
        with mock.patch.object(tracker, "discover", return_value=candidates), \
                mock.patch.object(tracker, "inspect_repository", return_value=GOOD_FACTS):
            pick = tracker.pick_for_level(
                CONFIG["learning_levels"][0], CONFIG, state, TODAY
            )

        self.assertEqual(pick["repository"]["full_name"], "example/next")
        self.assertEqual(pick["star_delta"], 100)
        self.assertEqual(state["last_seen_stars"]["example/next"], 1000)

    def test_skips_missing_repository_but_surfaces_other_api_errors(self):
        with mock.patch.object(tracker, "discover", return_value=[repository()]), \
                mock.patch.object(
                    tracker,
                    "inspect_repository",
                    side_effect=tracker.GitHubAPIError(
                        404, "https://api.github.com/repos/example/project"
                    ),
                ):
            self.assertIsNone(
                tracker.pick_for_level(
                    CONFIG["learning_levels"][0], CONFIG, self.state(), TODAY
                )
            )

        with mock.patch.object(tracker, "discover", return_value=[repository()]), \
                mock.patch.object(
                    tracker,
                    "inspect_repository",
                    side_effect=tracker.GitHubAPIError(
                        403, "https://api.github.com/repos/example/project"
                    ),
                ):
            with self.assertRaises(tracker.GitHubAPIError):
                tracker.pick_for_level(
                    CONFIG["learning_levels"][0], CONFIG, self.state(), TODAY
                )

    def test_report_and_index_are_clear_and_idempotent(self):
        pick = {
            "repository": repository(),
            "facts": GOOD_FACTS,
            "star_delta": 7,
            "score": 4.2,
        }
        report = tracker.render_report(TODAY.isoformat(), [("Level 1", pick)])
        self.assertIn("[example/project](https://github.com/example/project)", report)
        self.assertIn("README", report)

        with tempfile.TemporaryDirectory() as temporary_directory:
            index = Path(temporary_directory) / "INDEX.md"
            tracker.update_report_index(index, TODAY.isoformat(), [("Level 1", pick)])
            tracker.update_report_index(
                index, TODAY.isoformat(), [("Level 1", None)]
            )
            self.assertEqual(index.read_text().count(f"- [{TODAY}]"), 1)
            self.assertIn(": none", index.read_text())

    def test_load_state_rejects_invalid_shape(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            state_path = Path(temporary_directory) / "state.json"
            state_path.write_text(json.dumps({"picked_repositories": {}}))
            with self.assertRaises(ValueError):
                tracker.load_state(state_path)


if __name__ == "__main__":
    unittest.main()
