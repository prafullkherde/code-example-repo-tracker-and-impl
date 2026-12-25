import unittest
from src.example import list_packages

class TestPipfileParser(unittest.TestCase):
    def test_basic_parsing(self):
        sample = """
[packages]
requests = "==2.28.1"
flask = ">=2.0,<3.0"
"""
        expected = {"requests": "==2.28.1", "flask": ">=2.0,<3.0"}
        self.assertEqual(list_packages(sample), expected)

    def test_missing_section(self):
        sample = """
[dev-packages]
pytest = "*"
"""
        self.assertEqual(list_packages(sample), {})

if __name__ == "__main__":
    unittest.main()
