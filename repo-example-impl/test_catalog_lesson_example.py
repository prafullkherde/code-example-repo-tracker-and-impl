import io
import json
import unittest
import urllib.error
from types import SimpleNamespace
from unittest import mock

import catalog_lesson_example as catalog


def valid_lesson():
    return {
        "readme": (
            "# Lesson\n\n"
            "## Problem to solve\n"
            "## Mental model\n"
            "## Code map\n"
            "## Run\n"
            "## Validation\n"
            "## Trade-offs\n"
            "## Limitations\n"
            "## Video storyboard\n"
            "### Scene 1\nNarration Visual Code moment\n"
            "### Scene 2\nNarration Visual Code moment\n"
            "### Scene 3\nNarration Visual Code moment\n"
        ),
        "implementation": (
            "def solve(value):\n"
            "    return value\n\n"
            "if __name__ == '__main__':\n"
            "    print(solve(1))\n"
        ),
        "tests": (
            "import unittest\n"
            "from src.example import solve\n\n"
            "class SolveTests(unittest.TestCase):\n"
            "    def test_value(self):\n"
            "        self.assertEqual(solve(1), 1)\n"
        ),
        "case_study": (
            "# Case study\n\n"
            "## Problem\n## Context\n## Decision\n## Implementation\n"
            "## Validation\n## Trade-offs\n## Limitations\n"
        ),
    }


class CatalogLessonValidationTests(unittest.TestCase):
    def test_accepts_complete_lesson(self):
        catalog.validate_generated(valid_lesson())

    def test_rejects_unsafe_import(self):
        lesson = valid_lesson()
        lesson["implementation"] = "import importlib\n"
        with self.assertRaisesRegex(ValueError, "Forbidden import"):
            catalog.validate_generated(lesson)

    def test_rejects_missing_storyboard(self):
        lesson = valid_lesson()
        lesson["readme"] = lesson["readme"].replace("### Scene 3", "### Scene")
        with self.assertRaisesRegex(ValueError, "3 scenes"):
            catalog.validate_generated(lesson)

    def test_accepts_parenthesized_implementation_import(self):
        lesson = valid_lesson()
        lesson["tests"] = (
            "import unittest\n"
            "from src.example import (\n"
            "    solve,\n"
            ")\n\n"
            "class SolveTests(unittest.TestCase):\n"
            "    def test_value(self):\n"
            "        self.assertEqual(solve(1), 1)\n"
        )
        catalog.validate_generated(lesson)


class CatalogGenerationTests(unittest.TestCase):
    def test_json_validation_failure_retries_with_format_feedback(self):
        invalid = urllib.error.HTTPError(
            catalog.GROQ_API, 400, "Bad Request", {},
            io.BytesIO(b'{"error":{"code":"json_validate_failed"}}'),
        )
        response = mock.MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps({
            "choices": [{"message": {"content": json.dumps(valid_lesson())}}],
        }).encode()
        with (
            mock.patch.dict(catalog.os.environ, {"GROQ_API_KEY_FOR_CODE_EXAMPLES": "test-key"}),
            mock.patch.object(catalog.time, "sleep"),
            mock.patch.object(catalog.urllib.request, "urlopen", side_effect=[invalid, response]) as urlopen,
        ):
            catalog.request_groq({"id": "topic"}, "architecture-lessons")
        body = json.loads(urlopen.call_args_list[1].args[0].data)
        prompt = json.loads(body["messages"][1]["content"])
        self.assertIn("previous response was invalid JSON", prompt["requirements"][-1])

    def test_prompt_includes_import_policy_and_independent_test_imports(self):
        response = mock.MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps({
            "choices": [{"message": {"content": json.dumps(valid_lesson())}}],
        }).encode()
        with (
            mock.patch.dict(catalog.os.environ, {"GROQ_API_KEY_FOR_CODE_EXAMPLES": "test-key"}),
            mock.patch.object(catalog.urllib.request, "urlopen", return_value=response) as urlopen,
        ):
            catalog.request_groq({"id": "topic"}, "platform-lessons")
        body = json.loads(urlopen.call_args.args[0].data)
        prompt = json.loads(body["messages"][1]["content"])
        requirements = " ".join(prompt["requirements"])
        self.assertIn("imports in the implementation are not available in the tests", requirements)
        self.assertIn("sys", requirements)

    def test_generation_never_executes_generated_code(self):
        lesson = valid_lesson()
        lesson["implementation"] += "\nraise RuntimeError('must not run during generation')\n"
        args = SimpleNamespace(
            syllabus="syllabus", state="state", collection="ai-lessons",
            output_dir="output", runtime_retry=False,
        )
        with (
            mock.patch.object(catalog, "load_topics", return_value=[{"id": "topic"}]),
            mock.patch.object(catalog, "load_state", return_value={"used_topics": []}),
            mock.patch.object(catalog, "request_groq", return_value=lesson),
            mock.patch.object(catalog, "write_lesson") as write_lesson,
        ):
            catalog.generate(args)
        write_lesson.assert_called_once_with("output", "ai-lessons", {"id": "topic"}, lesson)

    def test_runtime_retry_preserves_feedback_after_structural_failure(self):
        invalid = valid_lesson()
        invalid["tests"] = "import unittest\n"
        args = SimpleNamespace(
            syllabus="syllabus", state="state", collection="platform-lessons",
            output_dir="output", runtime_retry=True,
        )
        with (
            mock.patch.object(catalog, "load_topics", return_value=[{"id": "topic"}]),
            mock.patch.object(catalog, "load_state", return_value={"used_topics": []}),
            mock.patch.object(catalog, "request_groq", side_effect=[invalid, valid_lesson()]) as request,
            mock.patch.object(catalog, "write_lesson"),
        ):
            catalog.generate(args)
        feedback = request.call_args.args[2]
        self.assertIn("independent runtime tests", feedback)
        self.assertIn("import the implementation", feedback)
