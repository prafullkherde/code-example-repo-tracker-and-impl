import base64
import contextlib
import copy
import io
import json
import tempfile
import unittest
import urllib.error
from datetime import date
from pathlib import Path
from unittest import mock

import example_repository_tracker as tracker


GATES = {
    "min_stars": 25,
    "max_age_days": 365,
    "per_query": 20,
    "inspect_limit_per_level": 10,
    "min_example_readme_bytes": 80,
    "max_code_files_per_example": 12,
    "max_source_file_bytes": 12000,
    "max_examples_per_repository": 3,
    "search_pause_seconds": 0,
    "require_license": True,
    "example_directory_names": ["examples", "lessons", "tutorials"],
}
LEVELS = {
    "learning_levels": [
        {
            "name": "L1 - Basics",
            "goal": "Learn one small concept.",
            "concept_keywords": ["basic", "basics", "function"],
            "concept_guides": {
                term: {"what": "A test concept.", "useful_for": "checking behavior."}
                for term in ("basic", "basics", "function")
            },
            "source_languages": ["python"],
            "queries": ["language:python topic:examples"],
        }
    ]
}
TODAY = date(2026, 12, 3)


def repository(name="example/project", stars=1000, pushed_at="2026-12-01T00:00:00Z",
               licensed=True, default_branch="main"):
    return {
        "full_name": name,
        "stargazers_count": stars,
        "pushed_at": pushed_at,
        "license": {"key": "mit"} if licensed else None,
        "default_branch": default_branch,
        "html_url": f"https://github.com/{name}",
        "description": "A useful example.",
        "language": "Python",
    }


def tree_file(path, size=300):
    return {"path": path, "type": "blob", "size": size}


def example_unit_facts():
    return {
        "tree_truncated": False,
        "has_tests": True,
        "example_rejections": {},
        "example_units": [
            {
                "path": "lessons/01_basics",
                "title": "Basics",
                "readme": "lessons/01_basics/README.en.md",
                "readme_is_english": True,
                "matched_concepts": ["basic", "function"],
                "matched_languages": ["python"],
                "code_files": [
                    "lessons/01_basics/demo.py",
                    "lessons/01_basics/exercise.py",
                    "lessons/01_basics/solution.py",
                ],
                "test_files": ["lessons/01_basics/test_exercise.py"],
                "source_overview": "This function returns a filtered list of records.",
                "source_overview_file": "lessons/01_basics/demo.py",
            }
        ],
    }


class ConfigurationAndQueryTests(unittest.TestCase):
    def test_build_query_uses_quality_gate_search_filters(self):
        self.assertEqual(
            tracker.build_query("topic:rag", GATES, TODAY),
            "topic:rag stars:>25 pushed:>2025-12-03 archived:false",
        )

    def test_config_validation_rejects_missing_or_invalid_fields(self):
        tracker.validate_quality_gates(GATES)
        tracker.validate_learning_levels(LEVELS)
        with self.assertRaises(ValueError):
            tracker.validate_quality_gates({**GATES, "per_query": True})
        with self.assertRaises(ValueError):
            tracker.validate_learning_levels(
                {"learning_levels": [{"name": "bad", "goal": "", "queries": []}]}
            )

    def test_discovery_records_result_counts_and_continues_after_query_error(self):
        good_response = {"items": [repository()]}
        diagnostics = tracker._new_diagnostics()
        with mock.patch.object(
            tracker,
            "github_api",
            side_effect=[tracker.GitHubAPIError(422, "search"), good_response],
        ):
            found = tracker.discover(
                {"queries": ["bad query", "good query"]}, GATES, TODAY, diagnostics
            )
        self.assertEqual([item["full_name"] for item in found], ["example/project"])
        self.assertEqual(diagnostics["search_results"], 1)
        self.assertEqual(len(diagnostics["query_errors"]), 1)

    def test_discovery_does_not_hide_authentication_failures(self):
        with mock.patch.object(
            tracker,
            "github_api",
            side_effect=tracker.GitHubAPIError(401, "search"),
        ):
            with self.assertRaises(tracker.GitHubAPIError):
                tracker.discover(
                    {"queries": ["topic:examples"]}, GATES, TODAY, tracker._new_diagnostics()
                )


class ExampleFolderDiscoveryTests(unittest.TestCase):
    def test_finds_small_documented_units_and_uses_nearest_english_readme(self):
        entries = [
            tree_file("README.md", 2000),
            tree_file("lessons/01_basics/README.md", 200),
            tree_file("lessons/01_basics/README.en.md", 250),
            tree_file("lessons/01_basics/demo.py"),
            tree_file("lessons/01_basics/solution.py"),
            tree_file("lessons/01_basics/test_exercise.py"),
            tree_file("examples/http/README.md", 300),
            tree_file("examples/http/python/server.py"),
            tree_file("examples/http/python/test_server.py"),
            tree_file("examples/with_english/README.en.md", 250),
            tree_file("examples/with_english/python/README.md", 200),
            tree_file("examples/with_english/python/main.py"),
            tree_file("src/application.py"),
            tree_file("tests/test_application.py"),
        ]
        units = tracker.discover_example_units(entries, GATES)
        by_path = {unit["path"]: unit for unit in units}

        self.assertEqual(
            set(by_path),
            {
                "lessons/01_basics",
                "examples/http/python",
                "examples/with_english/python",
            },
        )
        self.assertEqual(
            by_path["lessons/01_basics"]["readme"],
            "lessons/01_basics/README.en.md",
        )
        self.assertTrue(by_path["lessons/01_basics"]["readme_is_english"])
        self.assertEqual(by_path["examples/http/python"]["readme"], "examples/http/README.md")
        self.assertEqual(len(by_path["examples/http/python"]["code_files"]), 1)
        self.assertEqual(
            by_path["examples/with_english/python"]["readme"],
            "examples/with_english/README.en.md",
        )
        self.assertTrue(by_path["examples/with_english/python"]["readme_is_english"])

    def test_accepts_readme_less_folders_and_rejects_oversized_ones(self):
        gates = {**GATES, "max_code_files_per_example": 1}
        entries = [
            tree_file("examples/no_readme/main.py"),
            tree_file("examples/too_big/README.md"),
            tree_file("examples/too_big/one.py"),
            tree_file("examples/too_big/two.py"),
        ]
        units = tracker.discover_example_units(entries, gates)
        self.assertEqual([unit["path"] for unit in units], ["examples/no_readme"])
        self.assertIsNone(units[0]["readme"])

    def test_rejects_a_large_single_file_as_a_small_learning_example(self):
        entries = [
            tree_file("examples/python_function/README.md"),
            tree_file("examples/python_function/python_code.py", 17335),
        ]
        rejections = {}
        self.assertEqual(tracker.discover_example_units(entries, GATES, rejections), [])
        self.assertEqual(rejections["source_file_too_large"], 1)

    def test_skips_test_source_and_build_configuration_folders(self):
        entries = [
            tree_file("examples/feature/README.md"),
            tree_file("examples/feature/test/README.md"),
            tree_file("examples/feature/test/timeouts.ts"),
            tree_file("examples/feature/tests/export_function/README.md"),
            tree_file("examples/feature/tests/export_function/main.py"),
            tree_file("examples/plugin/README.md"),
            tree_file("examples/plugin/vitest.config.ts"),
            tree_file("examples/zig_example/README.md"),
            tree_file("examples/zig_example/build.zig"),
        ]
        self.assertEqual(tracker.discover_example_units(entries, GATES), [])

    def test_requires_concept_keyword_match_as_well_as_language(self):
        unit = {
            "path": "examples/plugin-smoke",
            "code_files": ["examples/plugin-smoke/vitest.config.ts"],
        }
        level = {
            "concept_keywords": ["llm", "prompt", "model"],
            "source_languages": ["typescript"],
        }
        self.assertEqual(tracker.score_concept_relevance(unit, level), 0)
        self.assertEqual(unit["matched_languages"], ["typescript"])
        self.assertEqual(unit["matched_concepts"], [])

    def test_concept_match_uses_folder_name_not_incidental_source_filename(self):
        unit = {
            "path": "examples/qaoa",
            "code_files": ["examples/qaoa/parse_raw_sat.py"],
        }
        level = {
            "concept_keywords": ["parser", "parsing"],
            "source_languages": ["python"],
        }
        self.assertEqual(tracker.score_concept_relevance(unit, level), 0)

    def test_foundation_excludes_cloud_function_deployments(self):
        config = json.loads(tracker.LEVELS_PATH.read_text(encoding="utf-8"))
        foundation = config["learning_levels"][0]
        unit = {
            "path": "examples/cloud-functions-act-as/function",
            "code_files": ["examples/cloud-functions-act-as/function/main.py"],
        }
        self.assertEqual(tracker.score_concept_relevance(unit, foundation), 0)

    def test_foundation_syllabus_accepts_all_supported_source_languages(self):
        config = json.loads(tracker.LEVELS_PATH.read_text(encoding="utf-8"))
        foundation = config["learning_levels"][0]
        self.assertEqual(set(foundation["source_languages"]), set(tracker.LANGUAGE_EXTENSIONS))

    def test_extracts_concise_source_authored_overview(self):
        source = '''def select_items(items):\n    """Returns matching items after applying the requested filters.\n\n    This is the example entry point.\n    """\n'''
        self.assertEqual(
            tracker.extract_source_overview(source, ".py"),
            "Returns matching items after applying the requested filters. This is the example entry point.",
        )
        self.assertIsNone(
            tracker.extract_source_overview("def select_items(items):\n    return items\n", ".py")
        )
        self.assertIsNone(
            tracker.extract_source_overview(
                "// You may not use this file except in compliance with the License.\n"
                "package example\n",
                ".go",
            )
        )
        self.assertIsNone(
            tracker.extract_source_overview(
                "// For more tutorials: https://learngoprogramming.com\npackage main\n",
                ".go",
            )
        )
        self.assertIsNone(
            tracker.extract_source_overview(
                "// 使用 net/http 包实现一个简单的 HTTP 服务器。\npackage main\n",
                ".go",
            )
        )
        self.assertEqual(
            tracker.extract_source_overview(
                "/* Keep the selected project outside model control, including ID-based reads. */\n",
                ".ts",
            ),
            "Keep the selected project outside model control, including ID-based reads.",
        )

    def test_source_file_reader_decodes_github_content(self):
        encoded = base64.b64encode(b"def example():\n    pass\n").decode("ascii")
        encoded = f"{encoded[:8]}\n{encoded[8:]}"
        with mock.patch.object(
            tracker, "github_api", return_value={"encoding": "base64", "content": encoded}
        ):
            self.assertEqual(
                tracker._read_repository_file("owner/repo", "main", "examples/demo.py"),
                "def example():\n    pass\n",
            )

    def test_keyword_matching_uses_word_boundaries_and_splits_camel_case(self):
        unit = {
            "path": "src/clients/go/samples/ListOperationsTask",
            "code_files": ["src/clients/go/samples/ListOperationsTask/main.go"],
        }
        level = {
            "concept_keywords": ["cli", "list", "task"],
            "source_languages": ["go"],
        }
        self.assertEqual(tracker.score_concept_relevance(unit, level), 2)
        self.assertEqual(unit["matched_concepts"], ["list", "task"])

    def test_inspection_handles_tree_truncation_and_malformed_payload(self):
        with mock.patch.object(tracker, "github_api", return_value={"tree": [], "truncated": True}):
            result = tracker.inspect_repository(repository(), GATES)
        self.assertTrue(result["tree_truncated"])
        with mock.patch.object(tracker, "github_api", return_value={"unexpected": []}):
            with self.assertRaises(RuntimeError):
                tracker.inspect_repository(repository(), GATES)


class CandidateSelectionTests(unittest.TestCase):
    def state(self, **overrides):
        return {
            "last_seen_stars": {},
            "selected_examples": {},
            **overrides,
        }

    def test_selects_small_example_folder_even_for_a_large_repository(self):
        repo = repository()
        facts = example_unit_facts()
        facts["example_units"][0]["path"] = "lessons/01_basics"
        diagnostics = tracker._new_diagnostics()
        with mock.patch.object(tracker, "discover", return_value=[repo]), \
                mock.patch.object(
                    tracker, "inspect_repository", side_effect=lambda *_: copy.deepcopy(facts)
                ):
            pick = tracker.pick_for_level(
                LEVELS["learning_levels"][0], GATES, self.state(), TODAY, diagnostics
            )
        self.assertEqual(pick["repository"]["full_name"], "example/project")
        self.assertEqual(pick["facts"]["example_units"][0]["path"], "lessons/01_basics")
        self.assertIn("basics", pick["facts"]["example_units"][0]["matched_concepts"])
        self.assertEqual(diagnostics["inspected"], 1)

    def test_reports_rejection_reasons_and_skips_missing_repositories(self):
        candidates = [
            repository("example/unlicensed", licensed=False),
            repository("example/missing"),
        ]
        diagnostics = tracker._new_diagnostics()
        with mock.patch.object(tracker, "discover", return_value=candidates), \
                mock.patch.object(
                    tracker,
                    "inspect_repository",
                    side_effect=tracker.GitHubAPIError(404, "tree"),
                ):
            pick = tracker.pick_for_level(
                LEVELS["learning_levels"][0], GATES, self.state(), TODAY, diagnostics
            )
        self.assertIsNone(pick)
        self.assertEqual(diagnostics["without_license"], 1)
        self.assertEqual(len(diagnostics["inspection_errors"]), 1)

    def test_rate_limit_errors_are_not_silently_ignored(self):
        with mock.patch.object(tracker, "discover", return_value=[repository()]), \
                mock.patch.object(
                    tracker,
                    "inspect_repository",
                    side_effect=tracker.GitHubAPIError(403, "tree"),
                ):
            with self.assertRaises(tracker.GitHubAPIError):
                tracker.pick_for_level(
                    LEVELS["learning_levels"][0], GATES, self.state(), TODAY
                )

    def test_transient_candidate_server_errors_are_reported_and_scan_continues(self):
        diagnostics = tracker._new_diagnostics()
        with mock.patch.object(tracker, "discover", return_value=[repository()]), \
                mock.patch.object(
                    tracker,
                    "inspect_repository",
                    side_effect=tracker.GitHubAPIError(503, "tree"),
                ):
            pick = tracker.pick_for_level(
                LEVELS["learning_levels"][0], GATES, self.state(), TODAY, diagnostics
            )
        self.assertIsNone(pick)
        self.assertIn("HTTP 503", diagnostics["inspection_errors"][0])

    def test_selected_examples_are_deduplicated_by_folder_not_repository(self):
        repo = repository()
        facts = example_unit_facts()
        facts["example_units"].append({
            "path": "examples/function_other",
            "title": "Other",
            "readme": "examples/function_other/README.md",
            "readme_is_english": False,
            "code_files": ["examples/function_other/main.py"],
            "test_files": [],
        })
        state = self.state(selected_examples={"example/project:lessons/01_basics": "2026-12-03"})
        with mock.patch.object(tracker, "discover", return_value=[repo]), \
                mock.patch.object(tracker, "inspect_repository", return_value=facts):
            pick = tracker.pick_for_level(
                LEVELS["learning_levels"][0], GATES, state, TODAY
            )
        self.assertEqual(
            pick["facts"]["example_units"][0]["path"], "examples/function_other"
        )

    def test_skips_previously_selected_examples_when_no_fresh_candidate_exists(self):
        repo = repository()
        facts = example_unit_facts()
        selected = {
            f"example/project:{unit['path']}": "2026-12-02"
            for unit in facts["example_units"]
        }
        diagnostics = tracker._new_diagnostics()
        with mock.patch.object(tracker, "discover", return_value=[repo]), \
                mock.patch.object(tracker, "inspect_repository", return_value=facts):
            pick = tracker.pick_for_level(
                LEVELS["learning_levels"][0],
                GATES,
                self.state(selected_examples=selected),
                TODAY,
                diagnostics,
            )
        self.assertIsNone(pick)
        self.assertEqual(diagnostics["already_selected_examples"], 1)

    def test_source_overview_falls_back_to_an_alternate_with_english_documentation(self):
        primary = {
            "repository": repository("example/non-english"),
            "facts": {"example_units": [{
                "path": "examples/http",
                "code_files": ["examples/http/main.go"],
                "concept_relevance": 1,
            }]},
            "score": 5,
            "is_repeat": False,
        }
        alternate = {
            "repository": repository("example/english"),
            "facts": {"example_units": [{
                "path": "examples/http",
                "code_files": ["examples/http/server.go"],
                "concept_relevance": 1,
            }]},
            "score": 4,
            "is_repeat": False,
        }
        primary["alternates"] = [alternate]
        diagnostics = tracker._new_diagnostics()
        picks = [(LEVELS["learning_levels"][0], primary, diagnostics)]

        with mock.patch.object(
            tracker,
            "_read_repository_file",
            side_effect=[
                "// 使用 net/http 实现服务器功能。\npackage main\n",
                "// This example handles one HTTP request and writes a response.\npackage main\n",
            ],
        ):
            tracker.add_source_overviews(picks)

        self.assertEqual(picks[0][1]["repository"]["full_name"], "example/english")
        self.assertEqual(diagnostics["without_source_overview"], 1)

    def test_candidate_without_source_explanation_is_not_persisted_as_selected(self):
        state = self.state(selected_examples={"old/repo:examples/old": "2026-12-01"})
        pick = {
            "repository": repository(),
            "facts": example_unit_facts(),
            "is_repeat": False,
        }
        pick["facts"]["example_units"][0].pop("source_overview")
        diagnostics = tracker._new_diagnostics()
        picks = [(LEVELS["learning_levels"][0], pick, diagnostics)]

        tracker.retain_explained_picks(picks, state, state["selected_examples"], TODAY)

        self.assertIsNone(picks[0][1])
        self.assertEqual(diagnostics["without_source_overview"], 1)
        self.assertEqual(state["selected_examples"], {"old/repo:examples/old": "2026-12-01"})

    def test_tracker_persists_folder_level_deduplication(self):
        state = self.state()
        repo = repository()
        facts = example_unit_facts()
        facts["example_units"].append({
            "path": "examples/function_other",
            "title": "Other",
            "readme": "examples/function_other/README.md",
            "readme_is_english": False,
            "code_files": ["examples/function_other/main.py"],
            "test_files": [],
        })
        facts["example_units"].extend([
            {
                "path": f"examples/function_extra_{index}",
                "title": f"Extra {index}",
                "readme": f"examples/function_extra_{index}/README.md",
                "readme_is_english": False,
                "code_files": [f"examples/function_extra_{index}/main.py"],
                "test_files": [],
            }
            for index in range(3)
        ])
        with mock.patch.object(tracker, "discover", return_value=[repo]), \
                mock.patch.object(
                    tracker, "inspect_repository", side_effect=lambda *_: copy.deepcopy(facts)
                ):
            first = tracker.run_tracker(LEVELS, GATES, state, TODAY)
            second = tracker.run_tracker(LEVELS, GATES, state, TODAY)
            third = tracker.run_tracker(LEVELS, GATES, state, TODAY)
        first_paths = {
            unit["path"]
            for _, pick, _ in first
            if pick
            for unit in pick["facts"]["example_units"]
        }
        second_paths = {
            unit["path"]
            for _, pick, _ in second
            if pick
            for unit in pick["facts"]["example_units"]
        }
        selected_today = {
            key for key, selected_date in state["selected_examples"].items()
            if selected_date == TODAY.isoformat()
        }
        self.assertTrue(first_paths)
        self.assertTrue(second_paths)
        self.assertTrue(first_paths.isdisjoint(second_paths))
        self.assertLessEqual(len(selected_today), tracker.MAX_EXAMPLES_PER_RUN)
        self.assertEqual(len(selected_today), 5)
        self.assertTrue(all(pick is None for _, pick, _ in third))

    def test_per_run_limit_is_ten_and_same_day_runs_have_no_daily_cap(self):
        state = self.state()
        repo = repository()
        facts = example_unit_facts()
        facts["example_units"].extend(
            {
                "path": f"examples/function_{index}",
                "title": f"Function {index}",
                "readme": f"examples/function_{index}/README.md",
                "readme_is_english": True,
                "matched_concepts": ["function"],
                "matched_languages": ["python"],
                "code_files": [f"examples/function_{index}/main.py"],
                "test_files": [],
            }
            for index in range(1, 12)
        )
        gates = {**GATES, "max_examples_per_repository": 20}
        with mock.patch.object(tracker, "discover", return_value=[repo]), \
                mock.patch.object(
                    tracker, "inspect_repository", side_effect=lambda *_: copy.deepcopy(facts)
                ):
            first = tracker.run_tracker(LEVELS, gates, state, TODAY)
            second = tracker.run_tracker(LEVELS, gates, state, TODAY)
        first_paths = {
            unit["path"]
            for _, pick, _ in first
            if pick
            for unit in pick["facts"]["example_units"]
        }
        second_paths = {
            unit["path"]
            for _, pick, _ in second
            if pick
            for unit in pick["facts"]["example_units"]
        }
        self.assertEqual(len(first_paths), 10)
        self.assertEqual(len(second_paths), 2)
        self.assertTrue(first_paths.isdisjoint(second_paths))
        self.assertEqual(len(state["selected_examples"]), 12)


class ErrorHandlingTests(unittest.TestCase):
    def test_open_text_retries_temporary_network_errors(self):
        response = mock.MagicMock()
        response.__enter__.return_value = response
        response.read.return_value = b"ok"
        with mock.patch.object(
            tracker.urllib.request,
            "urlopen",
            side_effect=[urllib.error.URLError("temporary"), response],
        ) as open_url, mock.patch.object(tracker.time, "sleep"):
            self.assertEqual(tracker._open_text("https://api.github.com/test", "json"), "ok")
        self.assertEqual(open_url.call_count, 2)

    def test_open_text_surfaces_non_retryable_api_status(self):
        request = tracker.urllib.request.Request("https://api.github.com/test")
        error = urllib.error.HTTPError(request.full_url, 403, "Forbidden", {}, None)
        with mock.patch.object(tracker.urllib.request, "urlopen", side_effect=error):
            with self.assertRaises(tracker.GitHubAPIError):
                tracker._open_text(request.full_url, "json")

    def test_load_state_migrates_old_repository_level_dedupe(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "state.json"
            path.write_text(json.dumps({
                "last_seen_stars": {"example/project": 100},
                "picked_repositories": {"example/project": "2026-12-03"},
            }))
            self.assertEqual(
                tracker.load_state(path),
                {"last_seen_stars": {"example/project": 100}, "selected_examples": {}},
            )


class ReportTests(unittest.TestCase):
    def test_implementation_queue_accumulates_unique_same_day_examples_without_daily_cap(self):
        def candidate(path):
            return {
                "learning_level": {"name": "L3", "goal": "Learn tools"},
                "repository": {"full_name": "example/project"},
                "example": {"path": path, "code_files": [{"path": f"{path}/main.py"}]},
            }

        previous = {
            "generated_at": "2026-12-03T12:00:00Z",
            "implementation_queue": [
                candidate("examples/one"),
                candidate("examples/two"),
            ],
        }
        current = {
            "generated_at": "2026-12-03T13:00:00Z",
            "implementation_queue": [
                candidate("examples/two"),
                candidate("examples/three"),
                candidate("examples/four"),
                candidate("examples/five"),
                candidate("examples/six"),
            ],
        }
        queue = tracker.build_implementation_queue(
            previous, current, date(2026, 12, 3)
        )
        self.assertEqual(
            [item["example"]["path"] for item in queue],
            [
                "examples/one",
                "examples/two",
                "examples/three",
                "examples/four",
                "examples/five",
                "examples/six",
            ],
        )
        self.assertEqual(
            tracker.build_implementation_queue(
                previous, current, date(2026, 12, 4)
            ),
            [],
        )

    def test_report_warns_when_fewer_than_five_fresh_examples_are_available(self):
        rendered = tracker.render_report(
            "2026-12-03T12:00:00Z",
            [(LEVELS["learning_levels"][0], None, tracker._new_diagnostics())],
        )
        self.assertIn("target 5, maximum 10 per run", rendered)
        self.assertIn("Only 0 fresh qualifying example folder(s) were found", rendered)

    def test_report_contains_folder_links_english_notes_and_learning_order(self):
        pick = {
            "repository": repository(),
            "facts": example_unit_facts(),
            "star_delta": 7,
            "score": 4.2,
        }
        diagnostics = tracker._new_diagnostics()
        report = tracker.render_report(
            "2026-12-03T12:34:56Z",
            [(LEVELS["learning_levels"][0], pick, diagnostics)],
        )
        self.assertIn("Small concepts to study", report)
        self.assertIn("`lessons/01_basics`", report)
        self.assertIn("README.en.md", report)
        self.assertIn("Exact concept:** basic", report)
        self.assertIn("Overview:**", report)
        self.assertIn(
            "What this code does:** This function returns a filtered list of records\\.",
            report,
        )
        self.assertIn("Folder evidence:** `lessons/01_basics` matches basic, function", report)
        self.assertIn("python; 3 implementation file(s)", report)
        self.assertIn("test_exercise.py", report)
        self.assertIn("read the demo/example → try the exercise → compare with the solution", report)
        self.assertIn("2026-12-03T12:34:56Z", report)

    def test_no_match_report_explains_search_and_quality_gate_results(self):
        diagnostics = tracker._new_diagnostics()
        diagnostics.update({
            "search_results": 12,
            "unique_repositories": 8,
            "inspected": 5,
            "without_documented_examples": 4,
        })
        report = tracker.render_report(
            "2026-12-03T12:34:56Z",
            [(LEVELS["learning_levels"][0], None, diagnostics)],
        )
        self.assertIn("8 unique repositories from 12 search results", report)
        self.assertIn("4 no eligible small example folder", report)

    def test_machine_report_has_stable_example_handoff_fields(self):
        pick = {
            "repository": repository(),
            "facts": example_unit_facts(),
            "star_delta": 7,
            "score": 4.2,
            "is_repeat": False,
        }
        payload = tracker.build_report_payload(
            "2026-12-03T12:34:56Z",
            [(LEVELS["learning_levels"][0], pick, tracker._new_diagnostics())],
        )

        self.assertEqual(payload["schema_version"], 1)
        self.assertEqual(payload["source"], "repo-finder")
        level = payload["learning_levels"][0]
        self.assertEqual(level["status"], "selected")
        self.assertEqual(level["selection"]["repository"]["full_name"], "example/project")
        example = level["selection"]["examples"][0]
        self.assertEqual(example["path"], "lessons/01_basics")
        self.assertEqual(example["readme_path"], "lessons/01_basics/README.en.md")
        self.assertEqual(example["code_files"][0]["path"], "lessons/01_basics/demo.py")
        self.assertEqual(example["test_files"][0]["path"], "lessons/01_basics/test_exercise.py")
        self.assertEqual(
            example["source_overview_url"],
            "https://github.com/example/project/blob/main/lessons/01_basics/demo.py",
        )

    def test_machine_report_marks_missing_level_selection(self):
        payload = tracker.build_report_payload(
            "2026-12-03T12:34:56Z",
            [(LEVELS["learning_levels"][0], None, tracker._new_diagnostics())],
        )
        self.assertEqual(payload["learning_levels"][0]["status"], "not_found")
        self.assertIsNone(payload["learning_levels"][0]["selection"])

    def test_machine_report_distinguishes_run_limit_from_not_found(self):
        diagnostics = tracker._new_diagnostics()
        diagnostics["run_limit_reached"] = 1
        payload = tracker.build_report_payload(
            "2026-12-03T12:34:56Z",
            [(LEVELS["learning_levels"][0], None, diagnostics)],
        )
        self.assertEqual(payload["learning_levels"][0]["status"], "run_limit_reached")
        self.assertIsNone(payload["learning_levels"][0]["selection"])

    def test_timestamped_index_keeps_multiple_runs_on_one_day(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            index = Path(temporary_directory) / "INDEX.md"
            picks = [(LEVELS["learning_levels"][0], None, tracker._new_diagnostics())]
            tracker.update_report_index(index, "2026-12-03T12:34:56.000000Z", picks)
            tracker.update_report_index(index, "2026-12-03T12:35:56.000000Z", picks)
            text = index.read_text()
            self.assertIn("20261203T123456000000Z.md", text)
            self.assertIn("20261203T123556000000Z.md", text)
            self.assertEqual(text.count("2026-12-03T"), 2)

    def test_main_writes_a_unique_timestamped_report_for_each_run(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            levels_path = root / "learning_levels.json"
            gates_path = root / "quality_gates.json"
            state_path = root / "tracker_state.json"
            reports_dir = root / "reports"
            levels_path.write_text(json.dumps(LEVELS))
            gates_path.write_text(json.dumps(GATES))
            picks = [
                (LEVELS["learning_levels"][0], None, tracker._new_diagnostics())
            ]
            with mock.patch.object(tracker, "LEVELS_PATH", levels_path), \
                    mock.patch.object(tracker, "QUALITY_GATES_PATH", gates_path), \
                    mock.patch.object(tracker, "STATE_PATH", state_path), \
                    mock.patch.object(tracker, "REPORTS_DIR", reports_dir), \
                    mock.patch.object(tracker, "run_tracker", return_value=picks), \
                    contextlib.redirect_stdout(io.StringIO()):
                tracker.main()
                tracker.main()

            reports = sorted(path for path in reports_dir.glob("*.md") if path.name != "INDEX.md")
            self.assertEqual(len(reports), 2)
            self.assertNotEqual(reports[0].name, reports[1].name)
            self.assertRegex(reports[0].name, r"^\d{8}T\d{12}Z\.md$")
            self.assertEqual((reports_dir / "INDEX.md").read_text().count("Z.md"), 2)
            json_reports = list(reports_dir.glob("*.json"))
            self.assertEqual(len(json_reports), 3)
            latest = json.loads((reports_dir / "latest.json").read_text())
            self.assertEqual(latest["schema_version"], 1)
            self.assertEqual(latest["learning_levels"][0]["status"], "not_found")


if __name__ == "__main__":
    unittest.main()
