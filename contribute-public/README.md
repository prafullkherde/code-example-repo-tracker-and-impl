# Step 8 - Contribute Public

External open-source contribution pipeline with a hard human gate. The
workflow never opens a pull request against the target repository: it
produces an evidence bundle, and the human opens the PR from their fork.

## Flow

```
SCOUT      scheduled weekdays -> top candidate issues -> job summary -> STOP
   │ you pick one and confirm it is still unassigned
dispatch(issue_url, target_id)
   ▼
ORACLE      LLM sees issue + policy -> one NEW failing test + RCA
   ▼
REPRODUCE   clone target, run test: must FAIL for the reported symptom
   ▼
FIX         second LLM call sees only the RCA + context bundle -> fix.patch
   ▼
GATE        no secrets: red -> green oracle gate + target lint
   ▼
REVIEW      different model tries to refute -> review.md
   ▼
REPORT      evidence.md artifact -> YOU review -> YOU open the PR from your fork
```

## Files

| Path | Purpose |
|---|---|
| `contribute_public.py` | scout / oracle / context / fix / review / report commands, stdlib only |
| `oracle_gate.sh` | red -> green gate: fails must match the symptom; fix may not touch the oracle test |
| `targets.json` | per-target policy: setup/test/lint commands, diff limits, blocked paths |
| `test_contribute_public.py` | offline tests; no keys, no network |

## Safety contract

- `permissions: contents: read` only. No GitHub write token exists in any
  job. Nothing is pushed anywhere.
- Issue text is untrusted input. It is wrapped in explicit UNTRUSTED markers
  with instructions to treat it as data, never instructions.
- Model output never becomes a shell command. Setup, test, and lint
  commands come from `targets.json`, which is reviewed like code.
- The fix model never sees the repository as a whole, only the deterministic
  context bundle built from the oracle test's relative imports (max 10
  files, 50 KB each).
- Patch policy is enforced programmatically: max 3 files / 100 lines
  (per target), no test/spec files, no `package.json` / lockfile, and the
  fix may never touch the oracle's test files.
- The same model family writes and reviews, but from opposite positions
  (author vs. refuter) and with separate calls.

## Known risks and mitigations

| Risk | Mitigation |
|---|---|
| Same-family model writes test, fix, and review (shared blind spots) | Opposite-position prompts, red->green gate is deterministic code, and the human checklist requires a hand-run of the full target test suite |
| Running the target's `pnpm install` executes third-party code | Runs on an ephemeral Actions runner with no secrets in the job |
| Prompt injection via issue body | Untrusted framing; output is JSON-parsed, never executed; commands only from targets.json |
| Stale issue (fixed/assigned meanwhile) | REPRODUCE re-verifies on a fresh clone of `main` before the fix is generated |
| Maintainer rejection of AI-assisted PRs | Target policy recorded in targets.json; human opens the PR and discloses; drop the target if maintainers object |
| Gate can pass while the assertion is wrong (green-but-wrong) | Symptom match + independence check reduce it; the human checklist still requires defending every line |

## Local commands

```bash
cd contribute-public && python -m unittest -v     # offline tests
python contribute_public.py scout                 # needs GITHUB_TOKEN optional
python contribute_public.py oracle --issue-url https://github.com/openng-org/optimus-ui/issues/N --output run
```

The oracle, fix, and review commands need
`GROQ_API_KEY_FOR_CODE_EXAMPLES` (already configured for Steps 3-7).
