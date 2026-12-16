# Repo Finder

Daily discovery of small code folders for each configured learning level. This
subproject searches GitHub, inspects repository trees, and links directly to an
example folder, its README when available, source files, and tests. Reports add
a concise syllabus-based concept overview; they aim to surface one teachable
concept, not ask you to read an entire repository.

This is a focused companion to the existing Repo Trend Tracker. The existing
project measures repository growth and lifecycle; this project finds
approachable examples for learning and implementation. It does not modify or
depend on the existing tracker.

## What it does

1. Searches GitHub for projects matching the focused query list in
   `learning_levels.json`.
2. Inspects a bounded number of candidates and finds compact folders beneath
   paths such as `examples/`, `lessons/`, or `tutorials/`.
3. Prefers a folder with a small number of small source files; it links to
   README notes and tests when found, and still reports a learning card when a
   folder has no README.
4. Requires a license by default, checks the folder against that learning level's
   concept keywords and programming languages, and reads source comments/docstrings
   before selecting an example.
5. Ranks relevant candidates using activity, stars, English documentation, tests,
   and folder size.
6. Writes uniquely timestamped Markdown and JSON reports to the main
   repository's shared `../reports/` directory, updates
   `../reports/latest.json`, maintains `../reports/INDEX.md`, and tracks which
   example folders have appeared.

The **Step 1 - Discover Repository Examples** GitHub Actions workflow runs daily at 02:30 UTC
and can also be started manually. It runs the unit tests before making API calls
and commits report/state updates to the repository. When it succeeds, it
automatically starts **Step 2 - Generate Repository Examples**; if it fails,
implementation is not started.

## Run and test with GitHub Actions

1. Open the repository on GitHub and select **Actions**.
2. Select **Step 1 - Discover Repository Examples** from the workflow list.
3. Select **Run workflow**, choose the `main` branch, and confirm **Run workflow**.
4. Open the new run. The **Run unit tests** step should pass before the tracker
   makes GitHub API calls. The final step commits the daily report and
   `tracker_state.json` if they changed.
5. After a successful run, find the timestamped report under the main
   repository's `reports/` directory and its entry in `../reports/INDEX.md`.
   `../reports/latest.json` is the machine-readable handoff for the future
   `repo-example-impl/` subproject. Each Markdown report links to small folders,
   not just repository home pages.

The workflow is also scheduled for 02:30 UTC daily. It uses Python 3.12 and
Python's standard library only; there are no packages to install and no
repository secrets to configure. `GITHUB_TOKEN` is supplied automatically by
GitHub Actions. The workflow requests `contents: write` in its YAML; in the
repository's **Settings → Actions → General → Workflow permissions**, allow
workflows read and write access to contents if the commit step is denied.

## Repository layout

| Path | Purpose |
|---|---|
| `repo-finder/example_repository_tracker.py` | Discovery, folder inspection, scoring, diagnostics, and reporting |
| `repo-finder/learning_levels.json` | Learning goals and focused GitHub search queries |
| `repo-finder/quality_gates.json` | Search limits, small-folder rules, license requirement, and folder names |
| `repo-finder/test_example_repository_tracker.py` | Offline unit tests |
| `.github/workflows/daily-example-repository-tracker.yml` | Scheduled/manual Step 1 workflow; triggers Step 2 after success |
| `repo-finder/tracker_state.json` | Persisted observed stars and previously selected repositories |
| `reports/` | Shared reports, machine-readable handoff, and Markdown index |

## Run locally

Requires Python 3.11+ and uses only the standard library.

```bash
cd repo-finder
export GITHUB_TOKEN=<a GitHub token with public repository read access>
python -m unittest -v
python example_repository_tracker.py
```

The token improves API rate limits. The workflow uses its built-in
`GITHUB_TOKEN`; grant the repository's Actions workflow read/write access to
contents so it can commit generated reports and state.

Every run creates new timestamped `.md` and `.json` reports in the main
repository's `reports/` directory, including multiple manual runs on the same
day. `../reports/latest.json` always contains the latest successful run.
The finder targets at least one fresh example folder and selects at most ten
per run. It inspects up to 80 repositories per learning level (up from 40)
and returns up to 50 results per query (up from 40); query coverage is
broadened while existing license, size, and source-overview requirements remain
in place. Previously selected example folders are excluded across all runs;
the same-day implementation queue carries unimplemented selections forward
without a daily cap. If no fresh matches exist, the report warns and does not
reuse a previous example to fill the target.

## Quality gates and scoring

`quality_gates.json` is the separate configuration for operational limits and
quality requirements. A candidate needs a license (configurable) and at least
one small source-code folder under a recognized example/lesson/tutorial path.
README files are optional. A folder is selected only when at least one of its
source files contains an author-written comment or docstring that can support a
specific implementation overview; otherwise it is rejected rather than filled
with a guessed summary. Non-English source comments are not presented as
English summaries. The source-file count and per-file byte limit apply to that
folder, not the entire repository. Test, build, and configuration-only folders
are excluded. A test file is highlighted but is not mandatory for every example
folder.

Each level in `learning_levels.json` defines its learning goal, search queries,
`concept_keywords`, concept overviews, and accepted `source_languages`. A result
must match at least one concept keyword in its example-folder path and contain
code in a listed language; incidental words in source filenames and matching a
broad repository topic alone are not enough. L1 covers all languages currently
supported by the tracker. Folders nested under test directories are excluded so
test fixtures are not presented as implementation examples.

The score is:

```text
log10(stars)
+ 0.5 * log10(1 + star_change_since_last_seen)
+ recency_bonus
+ English-README and test-file signals
+ small-folder preference
```

Edit learning goals, GitHub query fragments, concept keywords, and languages in
`learning_levels.json`. Tune star/age thresholds, search breadth, inspection
budgets, accepted example folder names, and source-file limits in
`quality_gates.json`. Reports include per-level candidate counts and rejection
reasons, so widen query coverage or inspection budgets before relaxing quality
gates. Queries rely on GitHub repository topics/language metadata, so projects
without matching metadata may not appear.

Reports link to repository notes when available and do not reproduce or
machine-translate third-party documents. Each learning card includes the
syllabus definition/usefulness plus a short source-authored comment/docstring
from the implementation. This is evidence for what the example intends to do,
not an independent correctness review, a verified run command, or proof that
the tests were executed. Use the linked implementation and tests to confirm the
behavior before copying or adapting code.

## Interpretation and limitations

- A test file is evidence that tests exist, not proof of test quality or
  coverage.
- Star change is the difference since the tracker last inspected a candidate.
  A first-time candidate starts with a change of zero.
- Up to three small folders are reported for a selected repository; this is not
  a complete ranking of all its examples.
- Search results and repository metadata come from GitHub and can change
  between runs. This is a discovery aid, not an endorsement or security audit.
- Previously selected example folders are excluded from future selections.
  Each finder run targets one and selects at most ten fresh folders. The
  implementation queue accumulates distinct same-day selections across finder
  runs and resets on the next UTC day. A level can be `not_found` when no new
  eligible example is available; if the one-example target cannot be
  reached, the report says so rather than repeating an earlier folder.
