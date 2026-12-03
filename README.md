# Daily Code Example Learning Project

This repository contains two cooperating subprojects for a daily learning
workflow:

1. **`repo-finder/`** discovers and ranks small, focused code examples from
   GitHub. This is the first active subproject.
2. **`repo-example-impl/`** reads the latest finder report and creates one
   original, documented, tested Python lesson per day in the separate
   [`prafullkherde/code-examples`](https://github.com/prafullkherde/code-examples)
   repository.

The shared handoff is the root-level **`reports/`** directory. The finder
publishes human-readable Markdown and a versioned JSON report there. The future
implementation subproject can consume `reports/latest.json` without scraping
Markdown. The first finder run after this layout change creates `reports/latest.json`.
See [`reports/README.md`](reports/README.md) for the contract and
[`repo-example-impl/README.md`](repo-example-impl/README.md) for Phase 2,
including the Groq model, secret requirements, tests, and publishing flow.

## Start with the finder

See [`repo-finder/README.md`](repo-finder/README.md) for how discovery works,
configuration, local commands, and the daily GitHub Actions workflow. To run
its offline tests locally:

```bash
cd repo-finder
python -m unittest -v
```

The scheduled/manual workflow runs the tests, publishes reports to `reports/`,
and saves finder state in `repo-finder/tracker_state.json`.

## Repository layout

| Path | Responsibility |
|---|---|
| `repo-finder/` | Current discovery implementation, its configuration, tests, and state |
| `reports/` | Shared Markdown and JSON handoff for both subprojects |
| `.github/workflows/` | Repository-level automation that runs the finder |
| `repo-example-impl/` | Report consumer, Groq-backed example generator, publisher, and offline tests |
| `prafullkherde/code-examples` | Separate destination repository for dated learning examples |
