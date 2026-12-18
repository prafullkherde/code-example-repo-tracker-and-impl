import io
import json
import os
import tempfile
import unittest
import urllib.error
from datetime import date, datetime, timezone
from pathlib import Path
from unittest import mock

import daily_example
import check_existing
import publish_example


def candidate_report():
    return {
        "schema_version": 1,
        "generated_at": "2026-12-03T12:00:00Z",
        "learning_levels": [
            {
                "name": "L3 - LLM basics",
                "goal": "Learn a model interaction.",
                "status": "selected",
                "selection": {
                    "repository": {
                        "full_name": "sample/repo",
                        "default_branch": "main",
                    },
                    "examples": [
                        {
                            "title": "Tool Calling",
                            "path": "examples/tools",
                            "url": "https://github.com/sample/repo/tree/main/examples/tools",
                            "matched_concepts": ["tool call"],
                            "matched_languages": ["python"],
                            "code_files": [{"path": "examples/tools/agent.py"}],
                            "test_files": [],
                        }
                    ],
                },
            }
        ],
    }


class CandidateTests(unittest.TestCase):
    def test_selects_first_report_candidate_and_builds_readable_24_hour_path(self):
        report = candidate_report()
        selected = daily_example.choose_candidate(report, date(2026, 12, 3))
        self.assertEqual(selected["repository"]["full_name"], "sample/repo")
        destination = daily_example.destination_for(
            selected,
            date(2026, 12, 4),
            datetime(2026, 12, 4, 15, 4, 5, tzinfo=timezone.utc),
        )
        self.assertEqual(
            destination,
            "examples/2026-12-04-20-34/tool-calling",
        )

    def test_destination_path_uses_readable_lesson_title_without_hash(self):
        first = daily_example.choose_candidate(candidate_report(), date(2026, 12, 3))
        second = json.loads(json.dumps(first))
        second["example"]["path"] = "examples/other-tools"
        timestamp = datetime(2026, 12, 3, 10, 0, 0, tzinfo=timezone.utc)
        self.assertEqual(
            daily_example.destination_for(first, date(2026, 12, 3), timestamp),
            daily_example.destination_for(second, date(2026, 12, 3), timestamp),
        )
        self.assertNotEqual(
            daily_example.destination_for(first, date(2026, 12, 3), timestamp),
            daily_example.destination_for(
                first, date(2026, 12, 3), timestamp.replace(minute=1)
            ),
        )

    def test_rejects_missing_or_incompatible_report(self):
        with self.assertRaisesRegex(ValueError, "schema_version"):
            daily_example.selected_candidates({"schema_version": 2})
        self.assertIsNone(daily_example.choose_candidate({
            "schema_version": 1,
            "learning_levels": [],
        }, date(2026, 12, 3)))

    def test_source_urls_and_paths_are_constrained(self):
        self.assertEqual(
            daily_example.raw_file_url("sample/repo", "main", "examples/a.py"),
            "https://raw.githubusercontent.com/sample/repo/main/examples/a.py",
        )
        with self.assertRaises(ValueError):
            daily_example.raw_file_url("sample/repo", "main", "../secret.py")
        with self.assertRaises(ValueError):
            daily_example.raw_file_url("bad/repo/name", "main", "a.py")

    def test_generation_prompt_requires_readme_to_match_code_and_tests(self):
        candidate = daily_example.choose_candidate(candidate_report(), date(2026, 12, 3))
        system, _ = daily_example.build_prompt(candidate, [], date(2026, 12, 3))
        self.assertIn("cross-check the README against the final source and tests", system)
        self.assertIn("If the code changes, revise the README to match.", system)
        self.assertIn("must not make real network requests", system)
        self.assertIn("specific concept taught", system)
        self.assertIn("make the Learning aim and Fundamentals specific", system)
        self.assertIn("from src.example import ...", system)


class GeneratedOutputTests(unittest.TestCase):
    def valid_files(self):
        return {
            "README.md": "\n".join(
                ["# Integer addition with input validation"]
                + [f"## {section}" for section in (
                    "Problem to solve", "Learning aim", "Fundamentals",
                    "Mental model", "How the code works", "Code map",
                    "Evidence and sources", "Video storyboard",
                    "Folder structure", "Requirements", "Run the example",
                    "Run the tests", "Expected result", "Try changing it",
                )]
            ) + "\nA user needs reliable totals.\ninput -> validation -> total\n"
            "[src/example.py](src/example.py) [tests/test_example.py](tests/test_example.py)\n"
            "## Evidence and sources\nThe repository source supports the problem.\n"
            "## Video storyboard\n### Scene 1\nNarration; visual; code moment.\n"
            "### Scene 2\nNarration; visual; code moment.\n"
            "### Scene 3\nNarration; visual; code moment.\n"
            "Run with: python src/example.py\nRun tests with: python -m unittest discover -s tests -v\n",
            "src/example.py": "def add(a, b):\n    return a + b\n",
            "tests/__init__.py": '"""Generated example tests."""\n',
            "tests/test_example.py": (
                "import unittest\nfrom src.example import add\n"
                "class AddTests(unittest.TestCase):\n"
                "    def test_sum(self):\n        self.assertEqual(add(2, 3), 5)\n"
            ),
        }

    def test_accepts_well_formed_example(self):
        files = daily_example.validate_generated_files(self.valid_files())
        self.assertIn("src/example.py", files)

    @mock.patch.object(daily_example.urllib.request, "urlopen")
    def test_retries_generated_output_that_does_not_import_implementation(self, urlopen):
        invalid_files = self.valid_files()
        invalid_files["tests/test_example.py"] = (
            "import unittest\n"
            "class AddTests(unittest.TestCase):\n"
            "    def test_sum(self):\n"
            "        self.assertEqual(2 + 3, 5)\n"
        )
        responses = []
        for files in (invalid_files, self.valid_files()):
            response = mock.MagicMock()
            response.__enter__.return_value.read.return_value = json.dumps({
                "choices": [{
                    "message": {"content": json.dumps(files)},
                }],
            }).encode("utf-8")
            responses.append(response)
        urlopen.side_effect = responses

        generated = daily_example.request_groq("system", "user", "test-key")

        self.assertIn("src/example.py", generated)
        self.assertEqual(urlopen.call_count, 2)
        second_request = json.loads(urlopen.call_args_list[1].args[0].data)
        self.assertIn(
            "previous response failed validation",
            second_request["messages"][0]["content"],
        )

    def test_requires_a_descriptive_readme_title(self):
        files = self.valid_files()
        files["README.md"] = files["README.md"].replace(
            "# Integer addition with input validation",
            "# Learning aim",
            1,
        )
        with self.assertRaisesRegex(ValueError, "descriptive lesson title"):
            daily_example.validate_generated_files(files)

    @mock.patch.object(daily_example.time, "sleep")
    @mock.patch.object(daily_example.urllib.request, "urlopen")
    def test_retries_groq_json_validation_failure(self, urlopen, sleep):
        error_body = io.BytesIO(json.dumps({
            "error": {
                "code": "json_validate_failed",
                "failed_generation": "x" * 1500,
            },
        }).encode("utf-8"))
        validation_error = urllib.error.HTTPError(
            daily_example.GROQ_API_URL, 400, "Bad Request", {}, error_body
        )
        response_body = json.dumps({
            "choices": [{
                "message": {"content": json.dumps(self.valid_files())},
            }],
        }).encode("utf-8")
        response = mock.MagicMock()
        response.__enter__.return_value.read.return_value = response_body
        urlopen.side_effect = [validation_error, response]

        generated = daily_example.request_groq("system", "user", "test-key")

        self.assertIn("src/example.py", generated)
        self.assertEqual(urlopen.call_count, 2)
        sleep.assert_called_once_with(1)

    @mock.patch.object(daily_example.time, "sleep")
    @mock.patch.object(daily_example.urllib.request, "urlopen")
    def test_retries_groq_transient_server_failure(self, urlopen, sleep):
        transient = urllib.error.HTTPError(
            daily_example.GROQ_API_URL,
            503,
            "Service Unavailable",
            {},
            io.BytesIO(b'{"error":{"message":"temporary outage"}}'),
        )
        response = mock.MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps({
            "choices": [{
                "message": {"content": json.dumps(self.valid_files())},
            }],
        }).encode("utf-8")
        urlopen.side_effect = [transient, response]

        generated = daily_example.request_groq("system", "user", "test-key")

        self.assertIn("src/example.py", generated)
        sleep.assert_called_once_with(1)

    @mock.patch.object(daily_example.time, "sleep")
    @mock.patch.object(daily_example.urllib.request, "urlopen")
    def test_waits_for_groq_rate_limit_window_before_retry(self, urlopen, sleep):
        rate_limited = urllib.error.HTTPError(
            daily_example.GROQ_API_URL,
            429,
            "Too Many Requests",
            {},
            io.BytesIO(json.dumps({
                "message": (
                    "Rate limit reached. Please try again in 33.3975s."
                ),
                "type": "tokens",
                "code": "rate_limit_exceeded",
            }).encode("utf-8")),
        )
        response = mock.MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps({
            "choices": [{
                "message": {"content": json.dumps(self.valid_files())},
            }],
        }).encode("utf-8")
        urlopen.side_effect = [rate_limited, response]

        generated = daily_example.request_groq("system", "user", "test-key")

        self.assertIn("src/example.py", generated)
        self.assertEqual(urlopen.call_count, 2)
        sleep.assert_called_once_with(33.3975)

    @mock.patch.object(daily_example.time, "sleep")
    @mock.patch.object(daily_example.urllib.request, "urlopen")
    def test_reduces_groq_request_after_payload_too_large(self, urlopen, sleep):
        too_large = urllib.error.HTTPError(
            daily_example.GROQ_API_URL,
            413,
            "Payload Too Large",
            {},
            io.BytesIO(
                b'{"code":"rate_limit_exceeded","message":"TPM limit"}'
            ),
        )
        response = mock.MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps({
            "choices": [{
                "message": {"content": json.dumps(self.valid_files())},
            }],
        }).encode("utf-8")
        urlopen.side_effect = [too_large, response]
        user = "Create a lesson\n\n" + json.dumps({
            "upstream_files": [{
                "path": "example.py",
                "url": "https://example.test/example.py",
                "content": "x" * (daily_example.MAX_PROMPT_SOURCE_CHARS + 500),
            }],
        })

        generated = daily_example.request_groq("system", user, "test-key")

        self.assertIn("src/example.py", generated)
        first_request = json.loads(urlopen.call_args_list[0].args[0].data)
        second_request = json.loads(urlopen.call_args_list[1].args[0].data)
        self.assertEqual(first_request["max_tokens"], daily_example.MAX_COMPLETION_TOKENS)
        self.assertEqual(
            second_request["max_tokens"],
            daily_example.MAX_COMPLETION_TOKENS - 1_000,
        )
        compacted_user = json.loads(
            second_request["messages"][1]["content"].split("\n\n", 1)[1]
        )
        self.assertEqual(
            len(compacted_user["upstream_files"][0]["content"]),
            daily_example.MAX_PROMPT_SOURCE_CHARS,
        )
        sleep.assert_called_once_with(1)

    def test_source_links_are_added_from_validated_report_metadata(self):
        candidate = daily_example.choose_candidate(candidate_report(), date(2026, 12, 3))
        files = daily_example.add_source_references(self.valid_files(), candidate)
        self.assertIn(
            "https://github.com/sample/repo/tree/main/examples/tools",
            files["README.md"],
        )
        self.assertIn("original teaching code", files["README.md"])

    @mock.patch.dict(os.environ, {"GROQ_API_KEY_FOR_CODE_EXAMPLES": "test-key"})
    @mock.patch.object(daily_example, "gather_source", return_value=[])
    @mock.patch.object(daily_example, "request_groq")
    def test_generate_writes_dated_lesson_and_provenance(self, request_groq, _gather_source):
        request_groq.return_value = self.valid_files()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            report_path = root / "latest.json"
            report_path.write_text(json.dumps(candidate_report()), encoding="utf-8")
            output_dir = root / "generated"

            daily_example.generate(
                report_path,
                output_dir,
                date(2026, 12, 3),
            )

            record = json.loads((output_dir / "source.json").read_text(encoding="utf-8"))
            generated_at = datetime.fromisoformat(record["generated_at"])
            self.assertEqual(
                record["directory"],
                daily_example.destination_for(
                    daily_example.choose_candidate(candidate_report(), date(2026, 12, 3)),
                    date(2026, 12, 3),
                    generated_at,
                    daily_example.lesson_title(
                        (output_dir / "README.md").read_text(encoding="utf-8")
                    ),
                ),
            )
            self.assertIn(
                "https://github.com/sample/repo/tree/main/examples/tools",
                (output_dir / "README.md").read_text(encoding="utf-8"),
            )
            request_groq.assert_called_once()

    def test_rejects_extra_files_invalid_python_and_incomplete_readme(self):
        with self.assertRaisesRegex(ValueError, "exactly"):
            daily_example.validate_generated_files({**self.valid_files(), "run.sh": ""})
        broken = self.valid_files()
        broken["src/example.py"] = "def broken(:\n"
        with self.assertRaisesRegex(ValueError, "invalid syntax"):
            daily_example.validate_generated_files(broken)
        incomplete = self.valid_files()
        incomplete["README.md"] = "# Short"
        with self.assertRaisesRegex(ValueError, "missing the"):
            daily_example.validate_generated_files(incomplete)


class ExistingExampleTests(unittest.TestCase):
    def test_preflight_skips_same_source_even_when_it_was_published_on_another_day(self):
        candidate = daily_example.choose_candidate(candidate_report(), date(2026, 12, 3))
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            examples_dir = root / "examples"
            source_record = examples_dir / "2026-12-02" / "old-slug" / "source.json"
            source_record.parent.mkdir(parents=True)
            source_record.write_text(json.dumps({
                "repository": {"full_name": "SAMPLE/REPO"},
                "example": {"path": "examples/tools"},
            }), encoding="utf-8")
            report_path = root / "latest.json"
            report_path.write_text(json.dumps(candidate_report()), encoding="utf-8")

            self.assertTrue(
                daily_example.is_implemented(
                    candidate, examples_dir
                )
            )
            should_generate, _, candidate_index = check_existing.should_generate(
                report_path, examples_dir, date(2026, 12, 3)
            )
            self.assertFalse(should_generate)
            self.assertIsNone(candidate_index)

    def test_preflight_does_not_skip_an_unrelated_path_without_metadata(self):
        candidate = daily_example.choose_candidate(candidate_report(), date(2026, 12, 3))
        with tempfile.TemporaryDirectory() as temporary:
            examples_dir = Path(temporary) / "examples"
            destination = (
                examples_dir.parent
                / daily_example.destination_for(
                    candidate,
                    date(2026, 12, 3),
                    datetime(2026, 12, 3, 10, 0, 0, tzinfo=timezone.utc),
                )
            )
            destination.mkdir(parents=True)
            self.assertFalse(
                daily_example.is_implemented(
                    candidate, examples_dir
                )
            )

    def test_preflight_allows_new_sources_and_skips_empty_reports(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            report_path = root / "latest.json"
            report_path.write_text(json.dumps(candidate_report()), encoding="utf-8")
            examples_dir = root / "examples"

            should_generate, _, candidate_index = check_existing.should_generate(
                report_path, examples_dir, date(2026, 12, 3)
            )
            self.assertTrue(should_generate)
            self.assertEqual(candidate_index, 0)

            report_path.write_text(json.dumps({
                "schema_version": 1,
                "generated_at": "2026-12-03T12:00:00Z",
                "learning_levels": [{
                    "name": "L1",
                    "status": "not_found",
                    "diagnostics": {"search_results": 20, "inspected": 5},
                }],
            }), encoding="utf-8")
            should_generate, message, candidate_index = check_existing.should_generate(
                report_path, examples_dir, date(2026, 12, 3)
            )
            self.assertFalse(should_generate)
            self.assertIn("L1: not_found", message)
            self.assertIn("20 search results", message)
            self.assertIsNone(candidate_index)

    def test_preflight_rejects_stale_report_with_warning(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            report_path = root / "latest.json"
            report_path.write_text(json.dumps(candidate_report()), encoding="utf-8")
            should_generate, message, candidate_index = check_existing.should_generate(
                report_path, root / "examples", date(2026, 12, 4)
            )
            self.assertFalse(should_generate)
            self.assertIn("latest finder report is stale", message)
            self.assertIsNone(candidate_index)

    def test_preflight_uses_local_date_for_utc_report_timestamps(self):
        report = candidate_report()
        report["generated_at"] = "2026-12-02T21:00:00Z"
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            report_path = root / "latest.json"
            report_path.write_text(json.dumps(report), encoding="utf-8")
            should_generate, _, candidate_index = check_existing.should_generate(
                report_path, root / "examples", date(2026, 12, 3)
            )
        self.assertTrue(should_generate)
        self.assertEqual(candidate_index, 0)

    def test_preflight_selects_next_unimplemented_candidate(self):
        report = candidate_report()
        second_example = json.loads(json.dumps(report["learning_levels"][0]["selection"]["examples"][0]))
        second_example["title"] = "Second Tool"
        second_example["path"] = "examples/second-tools"
        second_example["code_files"] = [{"path": "examples/second-tools/agent.py"}]
        report["learning_levels"][0]["selection"]["examples"].append(second_example)
        candidate = daily_example.selected_candidates(report)[0]

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            examples_dir = root / "examples"
            source_record = examples_dir / "2026-12-03-10-00-00-000000-AM-UTC" / "old" / "source.json"
            source_record.parent.mkdir(parents=True)
            source_record.write_text(json.dumps({
                "repository": {"full_name": "sample/repo"},
                "example": {"path": "examples/tools"},
            }), encoding="utf-8")
            report_path = root / "latest.json"
            report_path.write_text(json.dumps(report), encoding="utf-8")

            should_generate, message, candidate_index = check_existing.should_generate(
                report_path, examples_dir, date(2026, 12, 3)
            )
            self.assertTrue(should_generate)
            self.assertEqual(candidate_index, 1)
            self.assertIn("examples/second-tools", message)

    def test_generator_warns_and_returns_without_output_when_report_has_no_examples(self):
        with tempfile.TemporaryDirectory() as temporary:
            report_path = Path(temporary) / "latest.json"
            report_path.write_text(json.dumps({
                "schema_version": 1,
                "learning_levels": [{
                    "name": "L2",
                    "status": "not_found",
                    "diagnostics": {"search_results": 3, "inspected": 2},
                }],
            }), encoding="utf-8")
            output_dir = Path(temporary) / "generated"
            with mock.patch("builtins.print") as print_message:
                result = daily_example.generate(
                    report_path, output_dir, date(2026, 12, 3)
                )
            self.assertIsNone(result)
            self.assertFalse(output_dir.exists())
            self.assertIn("L2: not_found", print_message.call_args.args[0])


class PublishingTests(unittest.TestCase):
    def test_orders_ui_roadmap_and_daily_sections(self):
        content = (
            "# Code examples\n\n"
            "## AI and other examples\n- daily\n\n"
            "## Folder structure\n```text\nexamples/\n```\n\n"
            "## Roadmap lessons\n- roadmap\n"
        )
        ordered = publish_example._order_collection_sections(content)
        self.assertLess(
            ordered.index("## Roadmap lessons"),
            ordered.index("## AI and other examples"),
        )
        self.assertLess(
            ordered.index("## AI and other examples"),
            ordered.index("## Folder structure"),
        )

    def test_publisher_supports_java_roadmap_lessons(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            generated = root / "generated"
            destination_repo = root / "repo"
            generated.mkdir()
            destination_repo.mkdir()
            (destination_repo / "README.md").write_text(
                "# Code examples\n\n"
                "## AI and other examples\n\n"
                "## Folder structure\n\n"
                "```text\n"
                "examples/\n"
                "└── YYYY-MM-DD-HH-MM/\n"
                "    └── <lesson-concept>/\n"
                "        ├── README.md\n"
                "        ├── source.json\n"
                "        ├── implementation source\n"
                "        └── tests\n"
                "```\n",
                encoding="utf-8",
            )
            record = {
                "date": "2026-12-05",
                "generated_at": "2026-12-05T03:45:00+00:00",
                "collection": "roadmap-lessons",
                "directory": "roadmap-lessons/2026-12-05-09-15/java-arrays",
                "lesson_title": "Java arrays for a task queue",
                "learning_level": "Roadmap - Java",
                "language": "Java",
            }
            for relative_path in publish_example.ALLOWED_FILES_BY_LANGUAGE["Java"]:
                target = generated / relative_path
                target.parent.mkdir(parents=True, exist_ok=True)
                if relative_path == "source.json":
                    target.write_text(json.dumps(record), encoding="utf-8")
                else:
                    target.write_text("example content\n", encoding="utf-8")

            publish_example.publish(generated, destination_repo)

            published = destination_repo / record["directory"]
            self.assertTrue((published / "src/Main.java").is_file())
            self.assertTrue((published / "tests/ExampleTest.java").is_file())
            self.assertFalse((published / "src/example.py").exists())
            index = (destination_repo / "README.md").read_text(encoding="utf-8")
            self.assertIn("## Roadmap lessons", index)
            self.assertEqual(index.count(publish_example.TIMEZONE_NOTE), 1)
            self.assertNotIn("UTC", index)
            self.assertIn(
                "2026-12-05 09:15 — Java arrays for a task queue "
                "(Roadmap - Java)",
                index,
            )
            self.assertIn("roadmap-lessons/", index)
            self.assertIn("<language>-<lesson-concept>/", index)
            self.assertIn("        └── tests\n```", index)
            self.assertIn(f"({record['directory']}/README.md)", index)

    def test_publisher_refuses_to_overwrite_an_existing_example(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            generated = root / "generated"
            destination_repo = root / "repo"
            generated.mkdir()
            (destination_repo).mkdir()
            (destination_repo / "README.md").write_text(
                "# Code examples\n\n"
                "## AI and other examples\n\n"
                "- [Old example](examples/2026-12-02/old/README.md)\n\n"
                "## Folder structure\n\n"
                "```text\nexamples/\n"
                "└── YYYY-MM-DD-HH-MM-SS-microseconds-AM-UTC/\n"
                "    └── <repository-and-concept>/\n```\n",
                encoding="utf-8",
            )
            record = {
                "date": "2026-12-03",
                "lesson_title": "Tool calling",
                "directory": "examples/2026-12-03-15-30/repo-tool-calling",
                "generated_at": "2026-12-03T10:00:00+00:00",
                "learning_level": "L3",
                "example": {"title": "Tool calling"},
            }
            for relative_path in publish_example.ALLOWED_FILES:
                target = generated / relative_path
                target.parent.mkdir(parents=True, exist_ok=True)
                if relative_path == "source.json":
                    target.write_text(json.dumps(record), encoding="utf-8")
                else:
                    target.write_text("example content\n", encoding="utf-8")

            publish_example.publish(generated, destination_repo)
            existing_source = (
                destination_repo / record["directory"] / "src/example.py"
            )
            original_source = existing_source.read_text(encoding="utf-8")
            existing_source.write_text("original content\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Refusing to overwrite"):
                publish_example.publish(generated, destination_repo)
            self.assertTrue(
                existing_source.is_file()
            )
            self.assertEqual(existing_source.read_text(encoding="utf-8"), "original content\n")
            self.assertNotEqual(existing_source.read_text(encoding="utf-8"), original_source)
            index = (destination_repo / "README.md").read_text(encoding="utf-8")
            self.assertEqual(index.count("Tool calling"), 1)
            self.assertLess(
                index.index("2026-12-03 15:30"),
                index.index("## Folder structure"),
            )
            self.assertEqual(index.count(publish_example.TIMEZONE_NOTE), 1)
            self.assertIn("Old example", index)
            self.assertIn("YYYY-MM-DD-HH-MM/", index)

    def test_publisher_rejects_path_traversal(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            generated = root / "generated"
            generated.mkdir()
            (generated / "source.json").write_text(
                json.dumps({"directory": "examples/../../.github"}),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "dated examples"):
                publish_example.publish(generated, root / "repo")


if __name__ == "__main__":
    unittest.main()
