# Daily Code Example Learning Project

This repository contains four learning-workflow subprojects:

1. **`repo-example-impl/ui-code-impl/`** tracks a focused Angular/React
   syllabus and generates tested TypeScript lessons for UI architecture,
   reactivity, state, testing, tooling, APIs, web standards, and delivery.
   The lessons are published through Step 4 in the `examples/` AI and other examples
   collection.
2. **`repo-example-impl/roadmap-impl/`** independently selects unused Java or
   Python syllabus topics and relevant project references, then creates one
   tested lesson per successful run. Roadmap lessons explicitly identify
   whether they cover Java or Python and are published under
   `roadmap-lessons/`.
3. **`repo-finder/`** discovers and ranks small, focused code examples from
   GitHub.
4. **`repo-example-impl/`** reads the latest finder report and creates original,
   documented, tested Python lessons from its unique candidates in the separate
   [`prafullkherde/code-examples`](https://github.com/prafullkherde/code-examples)
   repository. These are published last under `examples/` as AI and other examples.
   The planned AI-focused coverage catalog is maintained in
   `repo-example-impl/ai-code-impl/`.

The shared handoff is the root-level **`reports/`** directory. The finder
publishes human-readable Markdown and a versioned JSON report there. Phase 2
consumes `reports/latest.json` without scraping Markdown.
See [`reports/README.md`](reports/README.md) for the contract and
[`repo-example-impl/README.md`](repo-example-impl/README.md) for Phase 2,
including the Groq model, secret requirements, tests, and publishing flow.
See [`repo-example-impl/roadmap-impl/README.md`](repo-example-impl/roadmap-impl/README.md)
for the independent roadmap workflow.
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

The workflows are separate so the discovery report is committed before the
implementation reads it. Step 2 starts automatically after Step 1 completes
successfully. To start the pipeline manually:

1. Open this repository on GitHub and select **Actions → Step 1 - Repo Finder →
   Run workflow**. Choose `main` and start the run. Wait for it to succeed;
   this publishes `reports/latest.json` and triggers Step 2 automatically.
2. To rerun only implementation, select **Actions → Step 2 - Example
   Implementation → Run workflow**. It checks whether the selected source is
   already implemented, then generates and tests one lesson before publishing
   to `prafullkherde/code-examples`.
3. To run the independent syllabus path, select **Actions → Step 3 - Roadmap
   Implementation → Run workflow**. It chooses one unused Java or Python
   syllabus topic, tests the lesson, publishes it to
   `prafullkherde/code-examples/roadmap-lessons/`, and updates the no-repeat
   topic tracker here.
4. To test the Angular/React path after merging, select **Actions → Step 4 -
   UI Code Implementation → Run workflow** and leave `publish` disabled. It
   generates, type-checks, and tests one lesson without opening a destination
   PR. Enable `publish` only when you want the tested lesson PR created.

Step 1 is scheduled daily at 02:30 UTC. Step 2 has no separate schedule: it
runs only after a successful Step 1 run, so a failed discovery does not start
implementation using an older report. Step 3 runs daily at 08:00 and 20:00
Asia/Kolkata time (02:30 and 14:30 UTC); it does not depend on Step 1 and
attempts one fresh syllabus-based implementation per run. Both implementation
workflows need the configured Groq API key and code-examples token; Step 2 exits
successfully without generating if the report has no new selected example or
the source was already implemented.

Step 2, Step 3, and Step 4 share the `groq-lesson-generation` concurrency
group, so only one Groq-backed lesson generation can run at a time. Step 1
does not consume Groq and remains independent.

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
| `.github/workflows/daily-example-repository-tracker.yml` | Scheduled/manual Step 1 discovery workflow |
| `.github/workflows/daily-example-implementation.yml` | Step 2 workflow, automatically triggered by successful Step 1 runs and also manually dispatchable |
| `repo-example-impl/` | Report consumer, duplicate preflight, Groq-backed generator, publisher, and offline tests |
| `.github/workflows/daily-roadmap-implementation.yml` | Independent daily/manual Step 3 workflow, testing generated code without secrets before publishing |
| `repo-example-impl/roadmap-impl/` | Live Java/Python syllabus and project selector, generated lessons, no-repeat tracker, and workflow tests |
| `repo-example-impl/ai-code-impl/` | AI literacy, architecture, safety, evaluation, and operations coverage catalog |
| `.github/workflows/daily-ui-code-implementation.yml` | Daily/manual Step 4 workflow for tested Angular/React TypeScript lessons |
| `repo-example-impl/ui-code-impl/` | Angular/React syllabus catalog, generator, validator, tests, and no-repeat tracker |
| `prafullkherde/code-examples` | Separate destination repository for AI and other examples under `examples/` and Roadmap lessons under `roadmap-lessons/` |

Audit status and remediation history are recorded in [AUDIT.md](AUDIT.md).
