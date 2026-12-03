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
publishes human-readable Markdown and a versioned JSON report there. Phase 2
consumes `reports/latest.json` without scraping Markdown.
See [`reports/README.md`](reports/README.md) for the contract and
[`repo-example-impl/README.md`](repo-example-impl/README.md) for Phase 2,
including the Groq model, secret requirements, tests, and publishing flow.

## Requirements

- Python 3.12 in GitHub Actions (Python 3.11+ for the local scripts).
- No third-party Python packages; finder, generator, publisher, and tests use
  the Python standard library.
- For Phase 2 Actions runs, configure `GROQ_API_KEY_FOR_CODE_EXAMPLES` and
  `CODE_EXAMPLES_TOKEN` as repository Actions secrets. The former calls Groq
  using `openai/gpt-oss-120b`; the latter grants the workflow limited Git
  access to the separate `code-examples` repository. See the Phase 2 README
  for exact token creation steps and permissions.
- Phase 1 uses the built-in Actions `GITHUB_TOKEN`; no additional finder
  credential is needed for the scheduled/manual workflow.

## Run both workflows manually

The workflows are separate so you can inspect the discovery report before
generating an implementation. Run them in this order:

1. Open this repository on GitHub and select **Actions → Daily Repo Finder →
   Run workflow**. Choose `main` and start the run. Wait for it to succeed;
   this publishes `reports/latest.json`.
2. Select **Actions → Daily Example Implementation → Run workflow**. Choose
   `main` and start the run. It reads the latest report, generates one lesson,
   runs its generated tests without secrets, then publishes to
   `prafullkherde/code-examples` only if all checks pass.

The automatic schedules are 02:30 UTC for discovery and 03:00 UTC for
implementation. The Phase 2 run needs both configured secrets; if the report
has no selected example, it fails clearly and does not publish an empty lesson.

To run the offline tests locally, no keys or extra packages are needed:

```bash
cd repo-finder && python -m unittest -v
cd ../repo-example-impl && python -m unittest -v
```

For the full Phase 2 generation flow outside Actions, configure
`GROQ_API_KEY_FOR_CODE_EXAMPLES` and run the command in
[`repo-example-impl/README.md`](repo-example-impl/README.md). Local generation
does not publish to the destination repository.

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
| `.github/workflows/daily-example-repository-tracker.yml` | Scheduled/manual Phase 1 discovery workflow |
| `.github/workflows/daily-example-implementation.yml` | Scheduled/manual Phase 2 generation, test, and publish workflow |
| `repo-example-impl/` | Report consumer, Groq-backed example generator, publisher, and offline tests |
| `prafullkherde/code-examples` | Separate destination repository for dated learning examples |
