# Code Example Repository Tracker

Daily discovery of one small, actively maintained example repository for each
configured learning level. The tracker searches GitHub, applies explicit quality
gates, ranks candidates, and publishes a dated Markdown report.

This is a focused companion to the existing Repo Trend Tracker. The existing
project measures repository growth and lifecycle; this project finds
approachable, tested examples for learning and implementation. It does not
modify or depend on the existing tracker.

## What it does

1. Searches GitHub for repositories matching each level's configured topics,
   with a minimum star count, recent push, and non-archived status.
2. Inspects a bounded number of candidates for tests, README size, license,
   repository size, and dependency count.
3. Rejects candidates that cannot be verified against the quality gates.
4. Scores the remaining candidates using popularity, observed star change,
   recent activity, and a lower-dependency preference.
5. Selects at most one repository per level, without reusing previously selected
   repositories.
6. Writes `reports/YYYY-MM-DD.md`, maintains `reports/INDEX.md`, and persists
   selection and star-history state in `tracker_state.json`.

The GitHub Actions workflow runs daily at 02:30 UTC and can also be started
manually. It runs the unit tests before making API calls and commits report/state
updates to the repository.

## Repository layout

| Path | Purpose |
|---|---|
| `example_repository_tracker.py` | Discovery, quality checks, scoring, and reporting |
| `learning_levels.json` | Search queries and tuning thresholds |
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

Running a second time on the same UTC date is a no-op if that day's report
already exists. Regenerating a completed day requires restoring
`tracker_state.json` to its pre-run version as well as removing that day's
report; deleting only the report will not undo the prior selections.

## Quality gates and scoring

Hard gates require a recognizable test directory, a README at or above
`min_readme_bytes`, a license, a repository no larger than
`max_repository_size_kb`, and a parseable dependency manifest with no more than
`max_dependencies` direct dependencies. Repositories with an unreadable or
unparseable manifest are rejected rather than being treated as having zero
dependencies. Repositories without a recognized manifest are considered
dependency-free.

The score is:

```text
log10(stars)
+ 2 * log10(1 + star_change_since_last_seen)
+ recency_bonus
+ dependency_simplicity_bonus
```

Tune thresholds and `learning_levels[].queries` in `learning_levels.json`.
Queries rely on GitHub repository topics, so projects without matching topics
may not appear.

## Interpretation and limitations

- A test directory is evidence that tests exist, not proof of test quality or
  coverage.
- Dependency counts cover only the first recognized manifest and direct
  dependencies; Gradle and transitive dependencies are not evaluated.
- Star change is the difference since the tracker last inspected a candidate.
  A first-time candidate starts with a change of zero.
- One repository is chosen per level, not a complete ranking of every
  qualifying project.
- Search results and repository metadata come from GitHub and can change
  between runs. This is a discovery aid, not an endorsement or security audit.
- Selected repositories are not selected again unless `tracker_state.json` is
  intentionally changed.
