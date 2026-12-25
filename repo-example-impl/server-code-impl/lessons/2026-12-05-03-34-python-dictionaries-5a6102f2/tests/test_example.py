import unittest
from src.example import word_frequencies

class TestWordFrequencies(unittest.TestCase):
    def test_basic(self):
        text = "Hello world hello"
        expected = {"hello": 2, "world": 1}
        self.assertEqual(word_frequencies(text), expected)

    def test_empty(self):
        self.assertEqual(word_frequencies(""), {})
        self.assertEqual(word_frequencies("   "), {})

    def test_punctuation_and_case(self):
        text = "Python, python! PYTHON?"
        expected = {"python": 3}
        self.assertEqual(word_frequencies(text), expected)

if __name__ == "__main__":
    unittest.main()
