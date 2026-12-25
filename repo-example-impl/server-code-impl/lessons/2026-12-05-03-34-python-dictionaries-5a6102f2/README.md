# Dictionaries in Python

## Learning aim
Teach beginners how to create, access, modify, and iterate over dictionaries, and how to use a dictionary to count occurrences of items.

## Fundamentals
- Dictionaries store *key → value* pairs.
- Keys must be hashable and unique.
- Values can be any type.
- From Python 3.7 onward, insertion order is preserved.
- Common operations: creation (`{}` or `dict()`), lookup (`d[key]`), assignment (`d[key] = value`), deletion (`del d[key]`), iteration (`for k, v in d.items():`).

## How the code works
`src/example.py` defines a small utility function `word_frequencies(text: str) -> dict[str, int]` that:
1. Splits the input string into words using whitespace.
2. Normalises each word to lower‑case and strips punctuation.
3. Uses a dictionary to count how many times each word appears.
4. Returns the resulting dictionary.

The module also contains a tiny demo that runs when the file is executed directly.

## Requirements
- Python 3.12 (standard library only).

## Run the example
```bash
python src/example.py
```
You should see a printed dictionary with word counts for the sample sentence.

## Run the tests
```bash
python -m unittest discover -s tests -v
```
All tests must pass.

## Expected result
When running the example you will see something similar to:
```
{'hello': 2, 'world': 1, 'python': 1}
```
The unit tests verify that `word_frequencies` works for normal input, empty strings, and strings with punctuation.

## Try changing it
- Modify the `sample_text` variable in `example.py` to your own sentence and rerun.
- Change the function to ignore numbers or to return a list of the most common words.
- Experiment with dictionary comprehensions for the same task.

---

### Files
- `src/example.py` – implementation and demo.
- `tests/__init__.py` – makes the `tests` directory a package.
- `tests/test_example.py` – unit tests for the function.

## Live source references
- Developer-roadmap topic: [selected topic](https://raw.githubusercontent.com/nilbuild/developer-roadmap/master/roadmaps/python/content/dictionaries@bc9CL_HMT-R6nXO1eR-gP.md)
- This is original teaching code informed by the linked syllabus, not a copy of upstream implementation code.
