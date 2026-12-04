# Shared reports

`reports/` is the handoff between the repository's subprojects:

- `repo-finder/` writes one timestamped Markdown report and one timestamped
  JSON report per run.
- The latest machine-readable report is also written to `latest.json`.
- The future `repo-example-impl/` subproject should read `latest.json` and
  select an entry with `"status": "selected"`.

## JSON contract

The report uses UTF-8 JSON with `schema_version: 1`. Each `learning_levels`
entry includes its `name`, `goal`, `status`, and `diagnostics`. A selected
entry has a `selection` object containing the repository metadata and an
`examples` array. Each example includes its folder path and URL, code and test
file paths/URLs, matched concepts/languages, and any source-authored overview.
When no suitable example is found, `status` is `not_found` and `selection` is
`null`.
If the per-run limit stops a level before it is processed, `status` is
`run_limit_reached` and `selection` is `null`.

Consumers should tolerate unknown fields so the finder can extend the report
without breaking the handoff. A change to field meanings or removal of fields
requires a `schema_version` change.

Each finder run targets at least five fresh example folders and selects at
most ten. Previously selected example folders are excluded across runs.
`implementation_queue` accumulates distinct same-day selections without a
daily cap and resets on the next UTC date. The implementation workflow checks
which queue entries already exist and selects the next unfinished one.

Timestamped files are retained for history; `INDEX.md` links the Markdown
reports. `latest.json` is overwritten atomically on each successful finder run.
