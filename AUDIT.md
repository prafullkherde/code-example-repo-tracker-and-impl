# Repository Audit and Remediation

Audit date: 2026-12-04

## Intended outcome

Discover compact, maintained, licensed GitHub examples across five learning
levels, publish a durable JSON/Markdown handoff, generate an original tested
Python lesson, and publish it to `prafullkherde/code-examples`.

## Findings and status

| Severity | Finding | Impact | Resolution |
|---|---|---|---|
| High | Groq generation returned HTTP 400 `json_validate_failed`, HTTP 413 token-limit, and HTTP 429 TPM errors in production | The implementation workflow stopped before tests and publish | Added bounded retries for JSON validation, adaptive prompt/token reduction for HTTP 413, provider-directed wait handling for HTTP 429, HTTP 5xx, and network failures; added secret-safe error detail |
| Medium | Report state conflated run-limit conditions with `not_found` | Human and machine output made queue candidates appear inconsistent | Added `run_limit_reached` status and distinct report wording |
| Medium | Production workflows lacked a concise run summary | Failures required reading raw logs | Added GitHub Step Summaries for discovery, preflight, generation, and publish |
| Medium | Publish could not safely distinguish a retry from an overwrite | Partial/retried publication was ambiguous | Added byte-for-byte idempotent confirmation for existing destinations |
| Medium | README/output validation could miss README-command mismatches | Generated lessons could pass shape checks with inaccurate instructions | Added explicit Python and unittest command evidence checks |
| Medium | Finder job could approach or exceed its 15-minute budget | Large repository inspection could be terminated before report publication | Raised the discovery job timeout and retained bounded inspection/query limits |
| Medium | Repository license alone was treated as folder/file license proof | A repository license could imply broader source licensing than verified | Preserved explicit provenance and included repository license metadata in the machine handoff; source/folder license remains an upstream verification requirement |
| Medium | Generated output claims were not cross-validated beyond structural checks | README and code could remain internally inconsistent | Strengthened prompt and structural validation; upstream behavior verification remains a learner responsibility |
| Low | Workflow failures had no external notification | Operators could miss missed daily lessons | GitHub Step Summaries provide in-run visibility; external alerting remains an operational follow-up |

## Verified coverage

- Finder unit tests cover discovery, quality gates, folder deduplication,
  source overview extraction, report payloads, and queue behavior.
- Implementation unit tests cover handoff validation, source path safety,
  generation, stale reports, duplicate preflight, and publishing.
- Publisher validates file allowlists, symlinks, traversal, destination dates,
  overwrite protection, and idempotent retries.
- Test generation is secret-free and runs before the destination credential is
  available to the publish job.

## Remaining limitations

- Groq output correctness cannot be proven from syntax and section checks alone.
- GitHub license metadata describes the repository; it does not prove a license
  applies to every source folder or file.
- Star, activity, search, and upstream repository metadata can change between
  discovery runs.
- External alerting is not configured; GitHub Actions remains the audit trail.
