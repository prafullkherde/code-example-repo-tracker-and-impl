# Daily example implementation

This is Step 2 of the repository-example learning workflow. Step 1 discovers compact,
licensed examples and publishes a machine-readable handoff at
[`../reports/latest.json`](../reports/latest.json). Phase 2 reads that report,
checks the selected source and its tests/documentation, and asks Groq to create
up to ten original, beginner-friendly Python lessons per finder run in
[`prafullkherde/code-examples`](https://github.com/prafullkherde/code-examples).

The independent Java/Python syllabus workflow is Step 3, a separate subproject at
[`server-code-impl/`](server-code-impl/README.md). It reads current topics from
developer-roadmap and live project references from Project Based Learning and
Build Your Own X, tracks completed topics/references, and publishes successful
lessons within `server-code-impl/lessons/`. It does not depend on Phase 1 or change
the existing Step 2 workflow.

The Angular/React syllabus workflow is Step 4, a separate subproject at
[`ui-code-impl/`](ui-code-impl/README.md). It tracks focused lessons for
Angular internals, React rendering, TypeScript, micro-frontends, SSR/SSG,
state, testing, build tooling, APIs, web standards, and cloud delivery. It
uses a TypeScript/npm contract and publishes tested lessons under
`ui-lessons/<track>/`; isolated lessons do not replace framework capstones or
production deployment experience.

The next tracks are intentionally separate:

- [`ai-code-impl/`](ai-code-impl/TRACK.md) publishes AI application lessons to
  `ai-lessons/`, including dedicated RAG and MCP coverage.
- [`architecture-code-impl/`](architecture-code-impl/README.md) publishes
  system and solution architecture lessons to `architecture-lessons/`.
- The roadmap track's curated catalog covers Java/Python service-layer
  frameworks; [`server-code-impl/PLATFORM_TRACK.md`](server-code-impl/PLATFORM_TRACK.md)
  defines the separate Docker/Kubernetes path and its capstone boundary.

Each new lesson also carries a case study and an explicit status:
`conceptual`, `runnable`, `production-inspired`, or `capstone`.

Steps 5-7 use the destination collection's tracker state when selecting a
topic, falling back to the checked-in seed only if the destination has no
state. Generation checks structure without executing model output. A separate
job runs the generated tests without secrets; if they fail, the workflow makes
one fresh generation attempt and tests that output in another secret-free job.
Only the artifact from a passing test can be published. Both failed attempts
leave the workflow failed and the tracker unchanged. The retry increases Groq
usage and cannot guarantee that a generated lesson will pass.

The goal is to learn the underlying concept rather than copy a whole upstream
project: each dated example explains its learning aim and fundamentals, walks
through a small implementation, provides exact run/test instructions, and
includes standard-library `unittest` coverage. The generator is instructed to
check that README claims, commands, and expected output agree with the final
source and tests. The generated folder retains links to the discovery source so
you can compare the lesson with the original.

## What runs each day

1. **Step 2 - Generate Repository Examples** runs once daily at 09:00 IST
   (03:30 UTC) from the latest successful discovery report. It can also be
   started manually from the Actions page.
2. A read-only preflight checks every selected source against the destination
   repository and chooses the first one not yet implemented. If none are fresh,
   it exits successfully with a warning listing completed sources or finder
   search diagnostics; Groq is not called.
3. `daily_example.py` validates `reports/latest.json`, generates the exact
   candidate chosen by preflight, and retrieves only its bounded source, tests,
   and README from the public upstream repository. The source material is sent
   to Groq as reference context; it is treated as untrusted data, not as
   instructions.
4. Groq model `openai/gpt-oss-120b` returns a README, one Python implementation,
   and focused tests. The workflow rejects missing sections, extra files,
   oversized files, malformed Python, or tests that do not use `unittest`.
   If a completion fails structural validation, it receives one corrective
   retry with the validator's error before the generation job fails.
5. A separate job, with no API or destination-repository secret, executes the
   generated tests. Only after they pass does the publish job copy the
   restricted set of files to
   `code-examples/examples/YYYY-MM-DD-HH-MM/<lesson-concept>/` in IST 24-hour
   time, using a readable slug from the lesson's descriptive README title,
   update its index, and open and merge a pull request attributed to
   `prafullkherde`.

A successful generation and test run is not the same as a published example:
the `publish` job must run and complete. Step 4 manual runs publish by default;
test-only runs skip that job intentionally. If publishing is skipped, no
destination example or tracker-state update is expected.

Each implementation gets an India Standard Time (IST) date-and-minute folder
and a readable, concept-specific lesson folder. The README keeps consistent navigation
sections, while its title, learning aim, and fundamentals explain the specific
concept demonstrated by that example. Step 2 reruns move to
the next unimplemented example from the accumulated same-day finder queue;
once all queued examples are complete, later runs stop with a detailed warning.
The finder targets at least one fresh example and allows up to ten per run,
without a daily cap. The publisher
refuses to overwrite any existing path. If the finder has not published a valid
JSON report, an upstream file cannot be retrieved, or generation/tests fail,
the workflow fails without publishing an incomplete example.

## GitHub Actions secrets

Add these **repository secrets to
`prafullkherde/code-example-repo-tracker-and-impl`**, because that repository
runs the workflow:

| Secret | Purpose |
|---|---|
| `GROQ_API_KEY_FOR_CODE_EXAMPLES` | Project-specific Groq API key used only to generate these lessons with Groq's API. This is not an OpenAI key. |
| `CODE_EXAMPLES_TOKEN` | A fine-grained personal access token or app token used to read the separate private `code-examples` repository during preflight and open/merge a PR after tests pass. Grant **Contents: read and write** and **Pull requests: read and write** on that repository. |

`GITHUB_TOKEN` is automatically scoped to the tracker repository and cannot
access a different private repository. `CODE_EXAMPLES_TOKEN` is therefore
needed for the read-only preflight checkout and the later publish checkout. It
is not available to the model-generation or generated-test jobs. Never put
either token in files or logs.

### Create `CODE_EXAMPLES_TOKEN`

This token is Git authentication for the workflow, not an API key for Groq.
The workflow checks out the separate private `code-examples` repo and opens a
PR for each tested lesson, so the tracker repo's automatic `GITHUB_TOKEN` is
not sufficient.

1. While signed in as an account that can administer `prafullkherde/code-examples`,
   open GitHub **Settings → Developer settings → Personal access tokens →
   Fine-grained tokens → Generate new token**.
2. Set **Resource owner** to `prafullkherde`, choose an appropriate expiration,
   and under **Repository access** select **Only select repositories** →
   `code-examples`.
3. Under **Repository permissions**, grant **Contents: Read and write** and
   **Pull requests: Read and write**.
4. Generate the token and copy it once. In
   `prafullkherde/code-example-repo-tracker-and-impl`, open **Settings →
   Secrets and variables → Actions → New repository secret**. Set the name to
   `CODE_EXAMPLES_TOKEN` and paste the token as the value.
5. Store the Groq API key separately in the same tracker repository as
   `GROQ_API_KEY_FOR_CODE_EXAMPLES`.

The token value is only shown at creation. Do not commit it, put it in workflow
YAML, or print it in logs. Rotate it by creating a replacement with the same
limited access, updating the repository secret, and revoking the old token.

The workflow uses Groq's Chat Completions API and the model configured in the
reference project, `openai/gpt-oss-120b`. No `OPENAI_API_KEY` is used. Change
the model in `daily_example.py` only after confirming the replacement is
available to the Groq account and supports JSON-mode output.

## Run and test locally

The script and its tests use only Python's standard library:

```bash
cd repo-example-impl
python -m unittest -v
```

To generate from a current report, set `GROQ_API_KEY_FOR_CODE_EXAMPLES`, then run
from the repository root:

```bash
python repo-example-impl/daily_example.py \
  --report reports/latest.json \
  --output-dir generated-example
```

Generation downloads the selected public source files and makes a billable
Groq API request. It does not publish. The workflow tests generated code in a
separate job before providing the destination token to the publishing job.

## Repository layout

| Path | Purpose |
|---|---|
| `check_existing.py` | Checks the selected source and dated output path before any model call |
| `daily_example.py` | Validates Phase 1 data, generates the preflight-selected source, and writes the timestamped lesson |
| `publish_example.py` | Validates artifact paths, refuses overwrites, copies approved files, and updates the destination index |
| `test_daily_example.py` | Offline tests for handoff parsing, safe paths, output validation, and publishing |
| `.github/workflows/daily-example-implementation.yml` | Step 2 workflow: daily/manual preflight → generate → secret-free test → cross-repository publish |
| `.github/workflows/daily-ai-lesson-implementation.yml` | Daily Step 5 AI syllabus generation and publication |
| `.github/workflows/daily-architecture-lesson-implementation.yml` | Daily Step 6 architecture syllabus generation and publication |
| `.github/workflows/daily-platform-lesson-implementation.yml` | Daily Step 7 Docker/Kubernetes syllabus generation and publication |
| `catalog_lesson_example.py` | Shared safe generator for AI, architecture, and platform tracks |
| `../reports/latest.json` | Versioned JSON contract produced by Phase 1 |
| `prafullkherde/code-examples/ui-lessons/` | Dated UI lessons grouped by Angular, React, Next.js, or shared |
| `prafullkherde/code-examples/ai-lessons/` | Dated AI application and operations lessons |
| `prafullkherde/code-examples/architecture-lessons/` | Dated system and solution architecture lessons |
