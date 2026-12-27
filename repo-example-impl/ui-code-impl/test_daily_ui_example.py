import json
import subprocess
import tempfile
import textwrap
import unittest
import urllib.error
from unittest import mock
from pathlib import Path

import daily_ui_example as ui


class UiWorkflowPublicationTests(unittest.TestCase):
    def test_staged_lesson_must_match_generated_artifact(self):
        workflow = (
            Path(__file__).resolve().parents[2]
            / ".github/workflows/daily-ui-code-implementation.yml"
        ).read_text(encoding="utf-8")
        start = workflow.index("          git add README.md examples validation ui-lessons\n")
        end = workflow.index('          git commit -m "docs(ui):', start)
        stage_and_check = textwrap.dedent(workflow[start:end])
        check = stage_and_check[stage_and_check.index("mapfile -t lesson_sources"):]
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            generated = root / "generated-ui-lesson"
            lesson = root / "code-examples/ui-lessons/angular/lesson"
            generated.mkdir()
            lesson.mkdir(parents=True)
            for name in ("source.json", "example.ts"):
                (generated / name).write_text(name, encoding="utf-8")
                (lesson / name).write_text(name, encoding="utf-8")
            repo = root / "code-examples"
            (repo / "README.md").write_text("index\n", encoding="utf-8")
            (repo / "examples").mkdir()
            (repo / "validation").mkdir()
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            result = subprocess.run(
                ["bash", "-eo", "pipefail", "-c", stage_and_check],
                cwd=repo, capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            subprocess.run(
                ["git", "rm", "--cached", "-q", "ui-lessons/angular/lesson/example.ts"],
                cwd=repo, check=True,
            )
            result = subprocess.run(
                ["bash", "-eo", "pipefail", "-c", check],
                cwd=repo, capture_output=True, text=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Missing or mismatched", result.stderr)


def valid_files():
    return {
        "README.md": (
            "# Angular signals with a deterministic counter\n\n"
            "## Problem to solve\nA UI needs consistent updates.\n\n"
            "## Learning aim\nSignals.\n\n"
            "## Fundamentals\nDependencies.\n\n"
            "## Mental model\ninput -> signal -> rendered result\n\n"
            "## How the code works\nA tiny signal.\n\n"
            "## Code map\n[src/index.ts](src/index.ts) [tests/index.test.ts](tests/index.test.ts)\n\n"
            "## Evidence and sources\nThe syllabus source supports the concept.\n\n"
            "## Video storyboard\n### Scene 1\nNarration; visual; code moment.\n"
            "### Scene 2\nNarration; visual; code moment.\n"
            "### Scene 3\nNarration; visual; code moment.\n\n"
            "## Requirements\nNode.js 22.\n\n"
            "## Run the example\n`npm start`\n\n"
            "## Run the tests\n`npm test`\n\n"
            "## Expected result\nThe count updates.\n\n"
            "## Try changing it\nChange the initial count.\n"
        ),
        "package.json": json.dumps({
            "private": True,
            "scripts": {
                "start": "tsx src/index.ts",
                "typecheck": "tsc --noEmit",
                "test": "jest --runInBand",
            },
            "jest": {
                "preset": "ts-jest",
                "testEnvironment": "node",
            },
            "devDependencies": {
                "@types/jest": "29.5.14",
                "jest": "29.7.0",
                "ts-jest": "29.2.5",
                "tsx": "4.20.0",
                "typescript": "5.8.3",
            },
        }),
        "tsconfig.json": json.dumps({
            "compilerOptions": {"strict": True, "target": "ES2022", "module": "NodeNext"}
        }),
        "src/index.ts": "export const count = 1;\nconsole.log(count);\n",
        "tests/index.test.ts": (
            "import { count } from '../src/index';\n"
            "test('keeps the count deterministic', () => {\n"
            "  expect(count).toBe(1);\n"
            "});\n"
        ),
    }


class UiCatalogTests(unittest.TestCase):
    def test_catalog_is_complete_and_starts_with_angular(self):
        lessons = ui.load_catalog(Path(__file__).with_name("syllabus.json"))
        self.assertGreaterEqual(len(lessons), 18)
        frameworks = {lesson["framework"] for lesson in lessons}
        self.assertEqual(frameworks, {"Angular", "React", "Shared"})
        self.assertEqual(lessons[0]["id"], "angular/ivy-rendering")

    def test_change_detection_has_authoritative_contract(self):
        lessons = ui.load_catalog(Path(__file__).with_name("syllabus.json"))
        topic = next(item for item in lessons if item["id"] == "angular/change-detection")
        self.assertEqual(topic["contract"]["version"], 1)
        self.assertIn("reference-identity", topic["contract"]["categories"])
        self.assertEqual(
            topic["contract"]["required_exports"],
            ["createChangeDetectionDemo"],
        )

    def test_selects_first_unused_topic(self):
        lessons = [
            {"id": "angular/one"},
            {"id": "react/two"},
        ]
        self.assertEqual(
            ui.select_candidate(lessons, {"used_topics": ["angular/one"]})["id"],
            "react/two",
        )

    def test_fails_when_all_topics_are_used(self):
        with self.assertRaisesRegex(RuntimeError, "No unimplemented"):
            ui.select_candidate([{"id": "angular/one"}], {"used_topics": ["angular/one"]})

    def test_loads_recent_validation_feedback_without_trusting_extra_fields(self):
        with tempfile.TemporaryDirectory() as temporary:
            report_dir = Path(temporary) / "run-1"
            report_dir.mkdir()
            (report_dir / "validation-failure-report.json").write_text(
                json.dumps({
                    "topic_id": "angular/signals",
                    "failure_stage": "typecheck",
                    "first_failure": "TypeScript failed",
                    "outcomes": {"typecheck": "failure"},
                    "secret": "must not be forwarded",
                }),
                encoding="utf-8",
            )

            feedback = ui.load_validation_feedback(temporary)

            self.assertIn("angular/signals", feedback)
            self.assertIn("typecheck", feedback)
            self.assertNotIn("must not be forwarded", feedback)


class UiValidationTests(unittest.TestCase):
    def test_generator_owns_package_and_typescript_configuration(self):
        model_files = {
            "README.md": valid_files()["README.md"],
            "src/index.ts": valid_files()["src/index.ts"],
            "tests/index.test.ts": valid_files()["tests/index.test.ts"],
        }
        generated = ui.normalize_model_files(model_files)
        self.assertEqual(set(generated), ui.FILES)
        self.assertEqual(
            json.loads(generated["package.json"])["jest"],
            ui.JEST_CONFIG,
        )
        self.assertTrue(
            json.loads(generated["tsconfig.json"])["compilerOptions"]["strict"]
        )

    def test_accepts_safe_pinned_jest_package(self):
        self.assertEqual(set(ui.validate_generated_files(valid_files())), ui.FILES)

    def test_rejects_unknown_dependency_and_network_source(self):
        files = valid_files()
        package = json.loads(files["package.json"])
        package["dependencies"] = {"left-pad": "1.3.0"}
        files["package.json"] = json.dumps(package)
        with self.assertRaisesRegex(ValueError, "disallowed package"):
            ui.validate_generated_files(files)

        files = valid_files()
        files["src/index.ts"] = "export async function load() { return fetch('/data'); }\n"
        with self.assertRaisesRegex(ValueError, "forbidden API"):
            ui.validate_generated_files(files)

    def test_forbidden_api_error_includes_line_and_token(self):
        files = valid_files()
        files["src/index.ts"] = "const value = 1;\nexport const result = fetch('/data');\n"
        with self.assertRaisesRegex(ValueError, r"src/index\.ts:2 \('fetch\('"):
            ui.validate_generated_files(files)

    def test_allows_typescript_function_keyword(self):
        files = valid_files()
        files["src/index.ts"] = (
            "export function createLesson(value: number): number {\n"
            "  return value + 1;\n"
            "}\n"
        )
        ui.validate_generated_files(files)

    def test_retries_json_generation_failures_with_feedback(self):
        responses = [
            urllib.error.HTTPError(
                ui.GROQ_API,
                400,
                "Bad Request",
                {},
                mock.Mock(
                    read=lambda: (
                        b'{"error":{"code":"json_validate_failed",'
                        b'"failed_generation":"partial"}}'
                    )
                ),
            ),
            {
                "choices": [{
                    "message": {
                        "content": json.dumps({
                            "README.md": valid_files()["README.md"],
                            "src/index.ts": valid_files()["src/index.ts"],
                            "tests/index.test.ts": valid_files()["tests/index.test.ts"],
                        })
                    }
                }]
            },
        ]

        class FakeResponse:
            def __init__(self, payload):
                self.payload = payload

            def __enter__(self):
                return self

            def __exit__(self, *_):
                return False

            def read(self):
                return json.dumps(self.payload).encode()

        def open_url(request, timeout):
            response = responses.pop(0)
            if isinstance(response, Exception):
                raise response
            return FakeResponse(response)

        with mock.patch.object(
            ui.urllib.request, "urlopen", side_effect=open_url
        ):
            generated = ui.request_groq({"id": "angular/signals"}, "key")

        self.assertEqual(set(generated), ui.FILES)
        self.assertEqual(responses, [])

        files = valid_files()
        files["src/index.ts"] = "export const render = ɵrenderComponent;\n"
        with self.assertRaisesRegex(ValueError, "forbidden API"):
            ui.validate_generated_files(files)

    def test_requires_jest_tests_and_strict_typescript(self):
        files = valid_files()
        files["tests/index.test.ts"] = (
            "import { count } from '../src/index';\n"
            "test('has a count', () => expect(count).toBe(1));\n"
        )
        package = json.loads(files["package.json"])
        package["devDependencies"].pop("jest")
        files["package.json"] = json.dumps(package)
        with self.assertRaisesRegex(ValueError, "must use Jest"):
            ui.validate_generated_files(files)
        files = valid_files()
        config = json.loads(files["tsconfig.json"])
        config["compilerOptions"]["strict"] = False
        files["tsconfig.json"] = json.dumps(config)
        with self.assertRaisesRegex(ValueError, "strict"):
            ui.validate_generated_files(files)

    def test_contract_requires_its_export(self):
        lessons = ui.load_catalog(Path(__file__).with_name("syllabus.json"))
        topic = next(item for item in lessons if item["id"] == "angular/change-detection")
        with self.assertRaisesRegex(ValueError, "missing contract export"):
            ui.validate_generated_files(valid_files(), topic)


class UiPublishTests(unittest.TestCase):
    def test_orders_roadmap_before_daily_sections(self):
        content = (
            "# Code examples\n\n"
            "## AI and other examples\n- daily\n\n"
            "## Roadmap lessons\n- roadmap\n\n"
        )
        ordered = ui._order_collection_sections(content)
        self.assertLess(
            ordered.index("## Roadmap lessons"),
            ordered.index("## AI and other examples"),
        )

    def test_publish_records_topic_and_writes_daily_example(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            incoming = root / "incoming"
            incoming.mkdir()
            for path, content in valid_files().items():
                target = incoming / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content, encoding="utf-8")
            (incoming / "case-study.md").write_text(
                "# Case study\n\n## Problem\n\n## Context\n\n## Decision\n\n"
                "## Implementation\n\n## Validation\n\n## Trade-offs\n\n"
                "## Limitations\n",
                encoding="utf-8",
            )
            record = {
                "schema_version": 1,
                "language": "TypeScript",
                "framework": "Angular",
                "lesson_title": "Angular signals with a deterministic counter",
                "date": "2026-12-16",
                "generated_at": "2026-12-16T14:00:00+05:30",
                "collection": "ui-lessons",
                "topic": {"id": "angular/signals"},
                "topic_title": "Signals-based reactivity",
            }
            (incoming / "source.json").write_text(json.dumps(record), encoding="utf-8")
            project = root / "code-examples"
            project.mkdir()
            (project / "README.md").write_text(
                "# Code examples\n\n## Folder structure\n",
                encoding="utf-8",
            )
            state = project / "tracker_state.json"
            state.write_text(json.dumps({
                "schema_version": 1,
                "used_topics": [],
                "last_successful_run": None,
            }), encoding="utf-8")

            ui.publish(incoming, project, state)

            saved = json.loads(state.read_text(encoding="utf-8"))
            self.assertEqual(saved["used_topics"], ["angular/signals"])
            self.assertTrue(list((project / "ui-lessons/angular").glob("2026-12-16-14-00/*/README.md")))
            self.assertTrue(list((project / "ui-lessons/angular").glob("2026-12-16-14-00/*/case-study.md")))
            index = (project / "README.md").read_text()
            self.assertIn("## UI lessons", index)
            self.assertLess(
                index.index("Angular signals with a deterministic counter"),
                index.index("## Folder structure"),
            )


if __name__ == "__main__":
    unittest.main()
