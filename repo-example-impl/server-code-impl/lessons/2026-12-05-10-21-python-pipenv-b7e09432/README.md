# Pipenv Basics

## Learning aim
Understand what a Pipfile is, how Pipenv manages dependencies, and see a simple Python script that reads a Pipfile to list declared packages.

## Fundamentals
- **Pipenv** combines package management (`pip`) and virtual environments (`virtualenv`).
- It stores direct dependencies in a `Pipfile` and a locked deterministic snapshot in `Pipfile.lock`.
- The `Pipfile` uses a TOML‑like syntax with a `[packages]` table where each key is a package name and the value is a version specifier.

## How the code works
`src/example.py` contains a tiny parser that reads a `Pipfile` (provided as a multiline string) and extracts the package names and versions from the `[packages]` section. The function `list_packages()` returns a dictionary mapping package names to their version specifiers. When run as a script it prints the discovered packages.

## Requirements
- Python 3.12 (standard library only)

## Run the example
```bash
python src/example.py
```
Expected output (may vary if you edit the embedded Pipfile):
```
Found packages:
- requests ==2.28.1
- flask >=2.0,<3.0
```

## Run the tests
```bash
python -m unittest discover -s tests -v
```

## Expected result
All tests should pass, confirming that the parser correctly extracts package data from the sample Pipfile.

## Try changing it
Edit the `PIPFILE_CONTENT` string in `src/example.py` – add, remove, or change package entries – and re‑run the script or the tests to see how the output adapts.

## Live source references
- Developer-roadmap topic: [selected topic](https://raw.githubusercontent.com/nilbuild/developer-roadmap/master/roadmaps/python/content/pipenv@IWq-tfkz-pSC1ztZl60vM.md)
