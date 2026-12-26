import unittest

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

    def test_rejects_non_runnable_lesson(self):
        lesson = valid_lesson()
        lesson["tests"] = lesson["tests"].replace("solve(1), 1", "solve(1), 2")
        with self.assertRaisesRegex(ValueError, "failed"):
            catalog.validate_runnable(lesson)
