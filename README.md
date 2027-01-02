# Daily Code Example Learning Project

[![Repository CI](https://github.com/prafullkherde/code-example-repo-tracker-and-impl/actions/workflows/repository-ci.yml/badge.svg)](https://github.com/prafullkherde/code-example-repo-tracker-and-impl/actions/workflows/repository-ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

This project is an automated learning laboratory: it discovers focused
repositories, generates small lessons, validates them without secrets, and
publishes successful examples through pull requests.

## Project status

- Pull requests run repository CI across the finder, generator, server-code,
  and UI-code test suites.
- Steps 1-7 are active scheduled or manually triggered workflows for discovery
  and lesson generation.
- Lesson generation is incremental. A syllabus entry describes planned
  coverage; it is not evidence that every topic has already been implemented.
- Some lessons are deliberately conceptual models that use framework-free
  TypeScript or Python so they can run quickly and safely in CI. They must not
  be presented as complete Angular, React, cloud, or production deployments.
- Real framework applications and deployment exercises belong in explicitly
  labeled capstones.

This repository contains learning-workflow subprojects:

1. **`repo-example-impl/ui-code-impl/`** tracks a focused Angular/React
   syllabus and generates tested TypeScript lessons for UI architecture,
   reactivity, state, testing, tooling, APIs, web standards, and delivery.
   The lessons are published through Step 4 in the canonical `ui-lessons/`
   collection in the destination repository.
2. **`repo-example-impl/server-code-impl/`** independently selects unused Java or
   Python syllabus topics and relevant project references, then creates one
   tested lesson per successful run. Server-code lessons explicitly identify
   whether they cover Java or Python and are published under
   `roadmap-lessons/`.
3. **`repo-finder/`** discovers and ranks small, focused code examples from
   GitHub.
4. **`repo-example-impl/`** reads the latest finder report and creates original,
   documented, tested Python lessons from its unique candidates in the separate
   [`prafullkherde/code-examples`](https://github.com/prafullkherde/code-examples)
   repository. These are published last under the canonical `examples/` AI and
   other examples collection.
   The planned AI-focused coverage catalog is maintained in
   `repo-example-impl/ai-code-impl/`.

The shared handoff is the root-level **`reports/`** directory. The finder
publishes human-readable Markdown and a versioned JSON report there. Phase 2
consumes `reports/latest.json` without scraping Markdown.
See [`reports/README.md`](reports/README.md) for the contract and
[`repo-example-impl/README.md`](repo-example-impl/README.md) for Phase 2,
including the Groq model, secret requirements, tests, and publishing flow.
See [`repo-example-impl/server-code-impl/README.md`](repo-example-impl/server-code-impl/README.md)
for the independent server-code workflow.
See [`repo-example-impl/ui-code-impl/README.md`](repo-example-impl/ui-code-impl/README.md)
for the Angular/React syllabus, safety contract, and UI workflow.

## Requirements

- Python 3.12 in GitHub Actions (Python 3.11+ for the local scripts).
- No third-party Python packages; finder, generator, publisher, and tests use
  the Python standard library.
- For Phase 2 Actions runs, configure `GROQ_API_KEY_FOR_CODE_EXAMPLES` and
  `CODE_EXAMPLES_TOKEN` as repository Actions secrets. The former calls Groq
  using `openai/gpt-oss-120b`; the latter grants the workflow limited Git
  access to the separate `code-examples` repository. See the Phase 2 README
  for exact token creation steps and permissions.
- Step 3 uses `GROQ_API_KEY_FOR_CODE_EXAMPLES` to generate lessons,
  `CODE_EXAMPLES_TOKEN` to publish them to the separate
  `prafullkherde/code-examples` repository, and the built-in `GITHUB_TOKEN` to
  update this repository's lesson archive and topic tracker.
- Phase 1 uses the built-in Actions `GITHUB_TOKEN`; no additional finder
  credential is needed for the scheduled/manual workflow.

## Run the workflow pipeline

The workflows are separate so discovery and implementation remain independently
observable. Step 2 runs once daily from the latest successful report. To start
the pipeline manually:

1. Open this repository on GitHub and select **Actions → Step 1 - Discover
   Repository Examples →
   Run workflow**. Choose `main` and start the run; this publishes
   `reports/latest.json`.
2. To rerun only implementation, select **Actions → Step 2 - Generate
   Repository Examples → Run workflow**. It checks whether the selected source is
   already implemented, then generates and tests one lesson before publishing
   to `prafullkherde/code-examples`.
3. To run the independent syllabus path, select **Actions → Step 3 - Generate
   Server Code Lessons → Run workflow**. It chooses one unused Java or Python
   syllabus topic, tests the lesson, publishes it to
   `prafullkherde/code-examples/roadmap-lessons/`, and updates the no-repeat
   topic tracker here.
4. To run the Angular/React path, select **Actions → Step 4 - Generate UI
   Lessons → Run workflow**. `publish` is enabled by default, so a successful
   run generates, type-checks, tests, and opens/merges the destination PR.
   Disable it only for a test-only run.
5. Steps 5–7 generate one AI, architecture, and platform lesson per day. Each
   uses the same bounded generation, secret-free test, and destination PR gate.

Step 1 is scheduled weekly on Sunday at 02:30 UTC. Steps 2–7 each run once
daily: Step 3 at 02:30 UTC, Step 4 at 03:15 UTC, Step 2 at 03:30 UTC, Step 5
at 03:45 UTC, Step 6 at 04:00 UTC, and Step 7 at 04:15 UTC. All
implementation workflows need the configured Groq API key and code-examples
token. A completed catalog does not claim success: it fails explicitly when
no unused topic remains.

Steps 2–7 share the `groq-lesson-generation` concurrency
group, so only one Groq-backed lesson generation can run at a time. Step 1
does not consume Groq and remains independent.

Step 8 (contribute-public) runs its no-secret scout on weekdays at 04:30
UTC and lists candidate upstream issues in the job summary. The
contribution path is dispatched manually with a chosen issue URL and ends
with an evidence bundle for human review; it never opens a pull request
itself. See [`contribute-public/README.md`](contribute-public/README.md).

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
| `reports/` | Markdown and JSON handoff shared by Repo Finder and Step 2 |
| `.github/workflows/daily-example-repository-tracker.yml` | Scheduled/manual Step 1 repository-example discovery workflow |
| `.github/workflows/daily-example-implementation.yml` | Step 2 workflow for generated repository examples |
| `repo-example-impl/` | Report consumer, duplicate preflight, Groq-backed generator, publisher, and offline tests |
| `.github/workflows/daily-server-code-implementation.yml` | Independent daily/manual Step 3 workflow for generated Java/Python server code lessons |
| `repo-example-impl/server-code-impl/` | Live Java/Python syllabus and project selector, generated lessons, no-repeat tracker, and workflow tests |
| `repo-example-impl/ai-code-impl/` | AI literacy, architecture, safety, evaluation, and operations coverage catalog |
| `.github/workflows/daily-ui-code-implementation.yml` | Daily/manual Step 4 workflow for tested Angular/React TypeScript lessons |
| `repo-example-impl/ui-code-impl/` | Angular/React syllabus catalog, generator, validator, tests, and no-repeat tracker |
| `.github/workflows/daily-ai-lesson-implementation.yml` | Daily/manual Step 5 workflow for AI lessons |
| `.github/workflows/daily-architecture-lesson-implementation.yml` | Daily/manual Step 6 workflow for architecture lessons |
| `.github/workflows/daily-platform-lesson-implementation.yml` | Daily/manual Step 7 workflow for Docker/Kubernetes platform lessons |
| `contribute-public/` | Step 8 external-contribution pipeline: scout, oracle test, RCA, policy-checked fix, red→green gate, adversarial review, and a human-only PR gate |
| `.github/workflows/contribute-public.yml` | Daily scout plus manual-issue dispatch for the Step 8 external contribution pipeline; it never opens a PR itself |
| `repo-example-impl/catalog_lesson_example.py` | Shared safe Python generator for AI, architecture, and platform catalogs |
| `prafullkherde/code-examples` | Separate destination repository for AI and other examples under `examples/` and server-code lessons under `roadmap-lessons/` |

Audit status and remediation history are recorded in [AUDIT.md](AUDIT.md).

The destination repository is migrating older dated UI lessons out of
`examples/` into track-specific directories. See
[`MIGRATION.md`](MIGRATION.md) for the path policy and lesson-status labels.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for local checks, lesson expectations,
and the pull-request workflow. Issues and lesson suggestions are welcome,
especially when they identify a concrete framework behavior or runnable
capstone that the current catalog does not cover.

## License

This repository is licensed under the [MIT License](LICENSE). Discovered
upstream repositories and their source files may have separate licenses;
their provenance and licensing status must be verified before reuse.
