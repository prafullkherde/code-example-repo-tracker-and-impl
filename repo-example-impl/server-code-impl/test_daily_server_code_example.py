import io
import json
import tempfile
import unittest
import urllib.error
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

import daily_server_code_example as roadmap


def valid_python_files():
    return {
        "README.md": (
            "# Python arrays in a tiny task queue\n\n"
            "## Problem to solve\nA queue needs predictable access.\n"
            "## Learning aim\nArrays.\n## Fundamentals\nIndexes.\n"
            "## Mental model\ninput -> concept -> result\n"
            "## How the code works\nA list.\n## Requirements\nPython 3.12.\n"
            "## Code map\n[src/example.py](src/example.py) [tests/test_example.py](tests/test_example.py)\n"
            "## Evidence and sources\nThe syllabus source supports the concept.\n"
            "## Video storyboard\n### Scene 1\nNarration; visual; code moment.\n"
            "### Scene 2\nNarration; visual; code moment.\n"
            "### Scene 3\nNarration; visual; code moment.\n"
            "## Run the example\n`python src/example.py`\n"
            "## Run the tests\n`python -m unittest discover -s tests -v`\n"
            "## Expected result\nA result.\n## Try changing it\nChange a value.\n"
        ),
        "src/example.py": "def first(items):\n    return items[0]\n",
        "tests/__init__.py": "",
        "tests/test_example.py": (
            "import unittest\nfrom src.example import first\n"
            "class FirstTests(unittest.TestCase):\n"
            "    def test_first(self):\n        self.assertEqual(first([1]), 1)\n"
        ),
    }


def valid_java_files():
    return {
        "README.md": (
            "# Java arrays in a tiny task queue\n\n"
            "## Problem to solve\nA queue needs predictable access.\n"
            "## Learning aim\nArrays.\n## Fundamentals\nIndexes.\n"
            "## Mental model\ninput -> concept -> result\n"
            "## How the code works\nA list.\n## Requirements\nJava 21.\n"
            "## Code map\n[src/Main.java](src/Main.java) [tests/ExampleTest.java](tests/ExampleTest.java)\n"
            "## Evidence and sources\nThe syllabus source supports the concept.\n"
            "## Video storyboard\n### Scene 1\nNarration; visual; code moment.\n"
            "### Scene 2\nNarration; visual; code moment.\n"
            "### Scene 3\nNarration; visual; code moment.\n"
            "## Run the example\n`java -cp build Main`\n"
            "## Run the tests\n`javac -d build src/Main.java tests/ExampleTest.java`\n"
            "## Expected result\nA result.\n## Try changing it\nChange a value.\n"
        ),
        "src/Main.java": (
            "public class Main {\n"
            "  public static int first(int[] items) { return items[0]; }\n"
            "  public static void main(String[] args) { System.out.println(first(new int[]{1})); }\n"
            "}\n"
        ),
        "tests/ExampleTest.java": (
            "public class ExampleTest {\n"
            "  public static void main(String[] args) {\n"
            "    if (Main.first(new int[]{1}) != 1) throw new AssertionError();\n"
            "    System.out.println(\"Tests passed\");\n"
            "  }\n"
            "}\n"
        ),
    }


class CatalogTests(unittest.TestCase):
    def test_examples_are_grouped_by_minute_and_language_concept(self):
        generated_at = datetime(2026, 12, 5, 9, 50, tzinfo=timezone.utc)
        java_directory = roadmap.code_examples_directory(
            "Java", "Method Overloading and Overriding", generated_at
        )
        self.assertEqual(
            java_directory,
            "roadmap-lessons/2026-12-05-15-20/"
            "java-method-overloading-and-overriding",
        )
        self.assertNotEqual(
            roadmap.code_examples_directory(
                "Python", "Method Overloading and Overriding", generated_at
            ),
            java_directory,
        )

    def test_reads_java_and_python_links_from_both_live_catalog_shapes(self):
        pbl = """
## Java:
- [Build an interpreter](https://example.test/java)
## Python:
- [Build a parser](https://example.test/python)
"""
        byox = """
* [**Java / JavaScript**: _Build a renderer_](https://example.test/renderer)
* [**Python**: _Build a small model_](https://example.test/model)
"""
        links = roadmap._catalog_links(pbl, "project-based-learning")
        links += roadmap._catalog_links(byox, "build-your-own-x")
        self.assertEqual(
            {(item["language"], item["url"]) for item in links},
            {
                ("Java", "https://example.test/java"),
                ("Python", "https://example.test/python"),
                ("Java", "https://example.test/renderer"),
                ("Python", "https://example.test/model"),
            },
        )

    def test_excludes_video_http_and_security_offensive_references(self):
        catalog = """
## Java:
- [Build an interpreter](https://example.test/interpreter)
- [Build a VPN](https://example.test/vpn)
- [Video lesson](https://www.youtube.com/watch?v=example)
- [Insecure link](http://example.test/java)
"""
        links = roadmap._catalog_links(catalog, "project-based-learning")
        self.assertEqual([item["title"] for item in links], ["Build an interpreter"])
        self.assertFalse(roadmap._safe_learning_title("Break a CAPTCHA System"))
        self.assertFalse(roadmap._safe_learning_title("Java cryptography"))

    def test_selects_only_unused_language_topic_and_relevant_project(self):
        topics = {
            "Java": [
                {"id": "java/used.md", "title": "Used Java topic"},
                {"id": "java/new.md", "title": "New Java arrays topic"},
            ],
            "Python": [{"id": "python/new.md", "title": "New Python topic"}],
        }
        projects = [
            {
                "language": "Java",
                "url": "https://example.test/java",
                "title": "Java arrays project",
            },
            {
                "language": "Python",
                "url": "https://example.test/python",
                "title": "Python project",
            },
        ]
        state = {
            "used_topics": ["java/used.md", "python/new.md"],
            "used_projects": ["https://example.test/python"],
        }
        candidate = roadmap.select_candidate(
            topics, projects, state, chooser=mock.Mock(choice=lambda values: values[0])
        )
        self.assertEqual(candidate["language"], "Java")
        self.assertEqual(candidate["topic"]["id"], "java/new.md")
        self.assertEqual(candidate["project"]["url"], "https://example.test/java")

    def test_used_topic_is_skipped_but_same_concept_in_another_language_is_allowed(self):
        topics = {
            "Java": [{"id": "java/methods.md", "title": "Method overloading"}],
            "Python": [{"id": "python/methods.md", "title": "Method overloading"}],
        }
        candidate = roadmap.select_candidate(
            topics,
            [],
            {"used_topics": ["java/methods.md"], "used_projects": []},
            chooser=mock.Mock(choice=lambda values: values[0]),
        )
        self.assertEqual(candidate["language"], "Python")
        self.assertEqual(candidate["topic"]["id"], "python/methods.md")

    def test_omits_unrelated_project_references(self):
        projects = [{
            "language": "Python",
            "url": "https://example.test/face-recognition",
            "title": "Build a face recognition application",
        }]
        candidate = roadmap.select_candidate(
            {"Python": [{"id": "p", "title": "Pytest fixtures"}]},
            projects,
            {"used_topics": [], "used_projects": []},
            chooser=mock.Mock(choice=lambda values: values[0]),
        )
        self.assertIsNone(candidate["project"])

    def test_fails_explicitly_when_all_topics_are_used(self):
        with self.assertRaisesRegex(RuntimeError, "No unimplemented"):
            roadmap.select_candidate(
                {"Java": [{"id": "j", "title": "Java topic"}], "Python": []},
                [{"language": "Java", "url": "u", "title": "Java project"}],
                {"used_topics": ["j"], "used_projects": []},
            )

    @mock.patch.object(roadmap, "github_json")
    @mock.patch.object(roadmap, "fetch_text")
    def test_catalogs_are_loaded_from_live_github_sources(self, fetch_text, github_json):
        github_json.side_effect = [
            [{"type": "file", "name": "arrays@id.md", "path": "roadmaps/java/content/arrays@id.md"}],
            [{"type": "file", "name": "lists@id.md", "path": "roadmaps/python/content/lists@id.md"}],
        ]
        fetch_text.side_effect = [
            (
                "## Java:\n- [A Java project](https://example.test/java)\n"
                "## Python:\n- [A Python project](https://example.test/python)\n"
            ),
            (
                "* [**Java**: _A Java build_](https://example.test/java-build)\n"
                "* [**Python**: _A Python build_](https://example.test/python-build)\n"
            ),
        ]
        topics, projects = roadmap.load_live_catalogs()
        self.assertEqual(topics["Java"][0]["title"], "Arrays")
        self.assertEqual(topics["Python"][0]["title"], "Lists")
        self.assertEqual(len(projects), 4)
        self.assertEqual(github_json.call_count, 2)


class GeneratedLessonTests(unittest.TestCase):
    def test_validates_python_and_java_output_contracts(self):
        self.assertEqual(
            set(roadmap.validate_generated_files("Python", valid_python_files())),
            roadmap.LANGUAGE_FILES["Python"],
        )
        self.assertEqual(
            set(roadmap.validate_generated_files("Java", valid_java_files())),
            roadmap.LANGUAGE_FILES["Java"],
        )

    def test_rejects_broken_python_and_unsafe_java(self):
        broken_python = valid_python_files()
        broken_python["src/example.py"] = "def broken(:\n"
        with self.assertRaisesRegex(ValueError, "invalid"):
            roadmap.validate_generated_files("Python", broken_python)
        unsafe_python = valid_python_files()
        unsafe_python["src/example.py"] = "import os\n"
        with self.assertRaisesRegex(ValueError, "disallowed module"):
            roadmap.validate_generated_files("Python", unsafe_python)
        unsafe_java = valid_java_files()
        unsafe_java["src/Main.java"] += "\n// java.net.Socket\n"
        with self.assertRaisesRegex(ValueError, "safe-example"):
            roadmap.validate_generated_files("Java", unsafe_java)

    def test_rejects_equals_on_primitive_java_results(self):
        invalid_java = valid_java_files()
        invalid_java["tests/ExampleTest.java"] = invalid_java[
            "tests/ExampleTest.java"
        ].replace(
            "Main.first(new int[]{1}) != 1",
            "!Main.first(new int[]{1}).equals(1)",
        )
        with self.assertRaisesRegex(ValueError, "primitive method Main.first"):
            roadmap.validate_generated_files("Java", invalid_java)

    def test_python_allows_standard_library_but_rejects_external_packages(self):
        standard_library = valid_python_files()
        standard_library["src/example.py"] = (
            "import threading\n\ndef first(items):\n    return items[0]\n"
        )
        roadmap.validate_generated_files("Python", standard_library)
        external = valid_python_files()
        external["src/example.py"] = (
            "import requests\n\ndef first(items):\n    return items[0]\n"
        )
        with self.assertRaisesRegex(ValueError, "requests"):
            roadmap.validate_generated_files("Python", external)

    def test_requires_a_descriptive_h1_and_h2_readme_sections(self):
        generic_title = valid_python_files()
        generic_title["README.md"] = generic_title["README.md"].replace(
            "# Python arrays in a tiny task queue",
            "# Learning aim",
            1,
        )
        with self.assertRaisesRegex(ValueError, "descriptive H1"):
            roadmap.validate_generated_files("Python", generic_title)
        wrong_heading_level = valid_python_files()
        wrong_heading_level["README.md"] = wrong_heading_level["README.md"].replace(
            "## Learning aim", "# Learning aim", 1
        )
        with self.assertRaisesRegex(ValueError, "missing the 'learning aim'"):
            roadmap.validate_generated_files("Python", wrong_heading_level)

    def test_adds_live_source_links_to_the_generated_readme(self):
        candidate = {
            "topic": {"url": "https://example.test/roadmap"},
            "project": {"url": "https://example.test/project"},
        }
        files = roadmap.add_source_references(
            {"README.md": "# A focused topic lesson\n"}, candidate
        )
        self.assertIn("https://example.test/roadmap", files["README.md"])
        self.assertIn("https://example.test/project", files["README.md"])
        self.assertNotIn("not a copy", files["README.md"])
        self.assertNotIn("original teaching code", files["README.md"])

    def test_adds_syllabus_source_without_claiming_unrelated_project(self):
        candidate = {
            "topic": {"url": "https://example.test/roadmap"},
            "project": None,
        }
        files = roadmap.add_source_references(
            {"README.md": "# A focused topic lesson\n"}, candidate
        )
        self.assertIn("https://example.test/roadmap", files["README.md"])
        self.assertNotIn("project catalog reference", files["README.md"])
        self.assertNotIn("not a copy", files["README.md"])

    def test_prompt_supports_syllabus_only_generation(self):
        system, user = roadmap.build_prompt(
            {
                "language": "Python",
                "topic": {"url": "https://example.test/roadmap"},
                "project": None,
            },
            {"title": "Pytest fixtures", "description": "Fixture basics"},
            "",
        )
        self.assertIn("do not invent one", system)
        self.assertIn("glob", system)
        self.assertIn("text diagram", system)
        self.assertIn("test imports are independent", system)
        self.assertIsNone(json.loads(user)["related_project_catalog_reference"])

    @mock.patch.object(roadmap.time, "sleep")
    @mock.patch.object(roadmap.urllib.request, "urlopen")
    def test_groq_uses_json_mode_and_honors_rate_limit_retry_after(self, urlopen, sleep):
        limited = urllib.error.HTTPError(
            roadmap.GROQ_API,
            429,
            "Too Many Requests",
            {"Retry-After": "7"},
            io.BytesIO(b'{"error":"rate limited"}'),
        )
        response = mock.MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps({
            "choices": [{
                "message": {"content": json.dumps(valid_python_files())},
            }],
        }).encode("utf-8")
        urlopen.side_effect = [limited, response]
        candidate = {
            "language": "Python",
            "topic": {"url": "https://example.test/topic"},
            "project": {
                "url": "https://example.test/project",
                "title": "Project",
                "catalog": "test",
            },
        }

        generated = roadmap.request_groq(
            "Python",
            candidate,
            {"title": "Arrays", "description": "A syllabus"},
            "A tutorial",
            "test-key",
        )

        request = json.loads(urlopen.call_args_list[1].args[0].data)
        self.assertIn("JSON", request["messages"][0]["content"])
        self.assertEqual(request["response_format"], {"type": "json_object"})
        self.assertEqual(request["max_completion_tokens"], 3_000)
        self.assertEqual(request["reasoning_effort"], "low")
        self.assertIn("src/example.py", generated)
        sleep.assert_called_once_with(7.0)

    @mock.patch.object(roadmap.time, "sleep")
    @mock.patch.object(roadmap.urllib.request, "urlopen")
    def test_groq_does_not_spin_on_a_long_daily_rate_limit(self, urlopen, sleep):
        urlopen.side_effect = urllib.error.HTTPError(
            roadmap.GROQ_API,
            429,
            "Too Many Requests",
            {"Retry-After": "600"},
            io.BytesIO(b'{"error":"daily limit"}'),
        )
        with self.assertRaisesRegex(RuntimeError, "exceeds the 5-minute retry window"):
            roadmap.request_groq(
                "Python",
                {
                    "language": "Python",
                    "topic": {"url": "https://example.test/topic"},
                    "project": {"url": "https://example.test/project"},
                },
                {"title": "Arrays", "description": "A syllabus"},
                "A tutorial",
                "test-key",
            )
        urlopen.assert_called_once()
        sleep.assert_not_called()

    @mock.patch.object(roadmap.urllib.request, "urlopen")
    def test_groq_corrects_a_generic_readme_title(self, urlopen):
        invalid = valid_python_files()
        invalid["README.md"] = invalid["README.md"].replace(
            "# Python arrays in a tiny task queue", "# Learning aim", 1
        )
        responses = []
        for files in (invalid, valid_python_files()):
            response = mock.MagicMock()
            response.__enter__.return_value.read.return_value = json.dumps({
                "choices": [{
                    "message": {"content": json.dumps(files)},
                }],
            }).encode("utf-8")
            responses.append(response)
        urlopen.side_effect = responses
        candidate = {
            "language": "Python",
            "topic": {"url": "https://example.test/topic"},
            "project": {
                "url": "https://example.test/project",
                "title": "Project",
                "catalog": "test",
            },
        }

        generated = roadmap.request_groq(
            "Python",
            candidate,
            {"title": "Arrays", "description": "A syllabus"},
            "A tutorial",
            "test-key",
        )

        self.assertIn("src/example.py", generated)
        self.assertEqual(urlopen.call_count, 2)
        corrected_request = json.loads(urlopen.call_args_list[1].args[0].data)
        self.assertIn(
            "descriptive H1 title",
            corrected_request["messages"][0]["content"],
        )

    @mock.patch.object(roadmap.urllib.request, "urlopen")
    def test_groq_retains_multiple_validation_failures_for_correction(self, urlopen):
        first = valid_python_files()
        first["README.md"] = first["README.md"].replace("### Scene 3", "### Last scene")
        second = valid_python_files()
        del second["tests/__init__.py"]
        responses = []
        for files in (first, second, valid_python_files()):
            response = mock.MagicMock()
            response.__enter__.return_value.read.return_value = json.dumps({
                "choices": [{"message": {"content": json.dumps(files)}}],
            }).encode("utf-8")
            responses.append(response)
        urlopen.side_effect = responses
        candidate = {
            "language": "Python",
            "topic": {"url": "https://example.test/topic"},
            "project": None,
        }
        roadmap.request_groq(
            "Python", candidate, {"title": "Arrays", "description": "A syllabus"},
            "", "test-key",
        )
        self.assertEqual(urlopen.call_count, 3)
        request = json.loads(urlopen.call_args_list[2].args[0].data)
        prompt = request["messages"][0]["content"]
        self.assertIn("Video storyboard", prompt)
        self.assertIn("exactly the Python files", prompt)

    def test_publish_records_topic_and_project_only_after_test_job_calls_it(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            incoming = root / "incoming"
            incoming.mkdir()
            for path, content in valid_python_files().items():
                target = incoming / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content, encoding="utf-8")
            record = {
                "language": "Python",
                "lesson_title": "Python arrays in a tiny task queue",
                "date": "2026-12-05",
                "generated_at": "2026-12-05T03:30:00+00:00",
                "topic": {"id": "roadmaps/python/content/arrays@id.md"},
                "topic_title": "Arrays",
                "project": {
                    "url": "https://example.test/project",
                    "title": "Tiny queue",
                },
            }
            (incoming / "source.json").write_text(json.dumps(record), encoding="utf-8")
            project = root / "server-code-impl"
            project.mkdir()
            state_path = project / "tracker_state.json"
            state_path.write_text(json.dumps({
                "schema_version": 1,
                "used_topics": [],
                "used_projects": [],
                "last_successful_run": None,
            }), encoding="utf-8")

            roadmap.publish(incoming, project, state_path)

            saved_state = json.loads(state_path.read_text(encoding="utf-8"))
            self.assertEqual(saved_state["used_topics"], [record["topic"]["id"]])
            self.assertEqual(saved_state["used_projects"], [record["project"]["url"]])
            self.assertEqual(len(list((project / "lessons").iterdir())), 1)
            self.assertIn("Python arrays", (project / "INDEX.md").read_text())

    def test_publish_records_topic_without_project_reference(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            incoming = root / "incoming"
            incoming.mkdir()
            for path, content in valid_python_files().items():
                target = incoming / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content, encoding="utf-8")
            record = {
                "language": "Python",
                "lesson_title": "Python arrays in a tiny task queue",
                "date": "2026-12-05",
                "generated_at": "2026-12-05T03:30:00+00:00",
                "topic": {"id": "roadmaps/python/content/arrays@id.md"},
                "topic_title": "Arrays",
                "project": None,
            }
            (incoming / "source.json").write_text(json.dumps(record), encoding="utf-8")
            project = root / "server-code-impl"
            project.mkdir()
            state_path = project / "tracker_state.json"
            state_path.write_text(json.dumps({
                "schema_version": 1,
                "used_topics": [],
                "used_projects": [],
                "last_successful_run": None,
            }), encoding="utf-8")

            roadmap.publish(incoming, project, state_path)

            saved_state = json.loads(state_path.read_text(encoding="utf-8"))
            self.assertEqual(saved_state["used_topics"], [record["topic"]["id"]])
            self.assertEqual(saved_state["used_projects"], [])

    def test_tracker_only_publish_does_not_store_lesson_in_this_repository(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            incoming = root / "incoming"
            incoming.mkdir()
            for path, content in valid_python_files().items():
                target = incoming / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content, encoding="utf-8")
            record = {
                "language": "Python",
                "lesson_title": "Python arrays in a tiny task queue",
                "date": "2026-12-05",
                "generated_at": "2026-12-05T03:30:00+00:00",
                "topic": {"id": "roadmaps/python/content/arrays@id.md"},
                "topic_title": "Arrays",
                "project": None,
            }
            (incoming / "source.json").write_text(json.dumps(record), encoding="utf-8")
            project = root / "server-code-impl"
            project.mkdir()
            state_path = project / "tracker_state.json"
            state_path.write_text(json.dumps({
                "schema_version": 1,
                "used_topics": [],
                "used_projects": [],
                "last_successful_run": None,
            }), encoding="utf-8")

            roadmap.publish(incoming, project, state_path, tracker_only=True)

            saved_state = json.loads(state_path.read_text(encoding="utf-8"))
            self.assertEqual(saved_state["used_topics"], [record["topic"]["id"]])
            self.assertFalse((project / "lessons").exists())
            self.assertFalse((project / "INDEX.md").exists())


if __name__ == "__main__":
    unittest.main()
