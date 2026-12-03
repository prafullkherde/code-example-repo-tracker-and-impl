# Code Example Repository Tracker

Daily discovery of small, documented code folders for each configured learning
level. The tracker searches GitHub, inspects repository trees, and links directly
to a lesson or example folder, its English README when available, source files,
and tests. It aims to surface one teachable concept—not ask you to read an entire
repository.

This is a focused companion to the existing Repo Trend Tracker. The existing
project measures repository growth and lifecycle; this project finds
approachable examples for learning and implementation. It does not modify or
depend on the existing tracker.

## What it does

1. Searches GitHub for projects matching the focused query list in
   `learning_levels.json`.
2. Inspects a bounded number of candidates and finds compact folders beneath
   paths such as `examples/`, `lessons/`, or `tutorials/`.
3. Prefers a folder with a small number of source files and a local README;
   links to English notes, code, and tests are included when found.
4. Requires a license by default, checks the folder against that learning level's
   concept keywords and programming languages, and records why candidates fail.
5. Ranks relevant candidates using activity, stars, English documentation, tests,
   and folder size.
6. Writes a uniquely timestamped report for every run, maintains
   `reports/INDEX.md`, and tracks which example folders have already appeared.

The GitHub Actions workflow runs daily at 02:30 UTC and can also be started
manually. It runs the unit tests before making API calls and commits report/state
updates to the repository.

## Run and test with GitHub Actions

1. Open the repository on GitHub and select **Actions**.
2. Select **Daily Example Repository Tracker** from the workflow list.
3. Select **Run workflow**, choose the `main` branch, and confirm **Run workflow**.
4. Open the new run. The **Run unit tests** step should pass before the tracker
   makes GitHub API calls. The final step commits the daily report and
   `tracker_state.json` if they changed.
5. After a successful run, find the timestamped report under `reports/` and its
   entry in `reports/INDEX.md`. Each report links to small folders, not just
   repository home pages.

The workflow is also scheduled for 02:30 UTC daily. It uses Python 3.12 and
Python's standard library only; there are no packages to install and no
repository secrets to configure. `GITHUB_TOKEN` is supplied automatically by
GitHub Actions. The workflow requests `contents: write` in its YAML; in the
repository's **Settings → Actions → General → Workflow permissions**, allow
workflows read and write access to contents if the commit step is denied.

## Repository layout

| Path | Purpose |
|---|---|
| `example_repository_tracker.py` | Discovery, folder inspection, scoring, diagnostics, and reporting |
| `learning_levels.json` | Learning goals and focused GitHub search queries |
| `quality_gates.json` | Search limits, small-folder rules, license requirement, and folder names |
| `test_example_repository_tracker.py` | Offline unit tests |
| `.github/workflows/daily-example-repository-tracker.yml` | Scheduled/manual workflow |
| `tracker_state.json` | Persisted observed stars and previously selected repositories |
| `reports/` | Daily reports and their index |

## Run locally

Requires Python 3.11+ and uses only the standard library.

```bash
export GITHUB_TOKEN=<a GitHub token with public repository read access>
python -m unittest -v
python example_repository_tracker.py
```

The token improves API rate limits. The workflow uses its built-in
`GITHUB_TOKEN`; grant the repository's Actions workflow read/write access to
contents so it can commit generated reports and state.

Every run creates a new report named `reports/YYYYMMDDTHHMMSSffffffZ.md` in UTC,
including multiple manual runs on the same day. Previously reported example
folders are skipped; other folders from the same repository can still be selected.

## Quality gates and scoring

`quality_gates.json` is the separate configuration for operational limits and
quality requirements. A candidate needs a license (configurable) and at least
one small source-code folder under a recognized example/lesson/tutorial path
with a local or inherited README. The maximum source-file count applies to that
folder, not the entire repository. This allows a useful small sample inside a
larger project. Test, build, and configuration-only folders are excluded. A test
file is highlighted but is not mandatory for every example folder.

Each level in `learning_levels.json` defines its learning goal, search queries,
`concept_keywords`, and accepted `source_languages`. A result must match at least
one concept keyword in its example-folder path and contain code in a listed
language; incidental words in source filenames and matching a broad repository
topic alone are not enough. Folders nested under test directories are excluded
so test fixtures are not presented as implementation examples.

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

Reports link to a repository's English README (`README.en.md`) or English
lesson-specific notes when available. They do not reproduce or machine-translate
whole third-party documents. If no English notes exist, the report gives a short
English navigation guide based on the folder name, matched concept keywords,
language, and source/test filenames. This is a navigation summary, not a
translation or a claim that the code was executed.

## Interpretation and limitations

- A test file is evidence that tests exist, not proof of test quality or
  coverage.
- Star change is the difference since the tracker last inspected a candidate.
  A first-time candidate starts with a change of zero.
- Up to three small folders are reported for a selected repository; this is not
  a complete ranking of all its examples.
- Search results and repository metadata come from GitHub and can change
  between runs. This is a discovery aid, not an endorsement or security audit.
- Selected folders are not selected again unless `tracker_state.json` is
  intentionally changed.
