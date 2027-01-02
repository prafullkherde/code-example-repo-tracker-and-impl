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
  fix may never touch the oracle's test files. Blocked paths apply to the
  fix only — the oracle's test patch is instead required to add exactly
  one new file, the declared test file, and nothing else.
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

## How to use, end to end

All commands run from the repo root. The oracle/fix/review commands need
`GROQ_API_KEY_FOR_CODE_EXAMPLES` (already configured for Steps 3-7); scout
optionally reads `GITHUB_TOKEN` for a higher rate limit.

```bash
# 0. offline sanity check (no keys, no network)
cd contribute-public && python -m unittest -v && cd ..

# 1. SCOUT - list candidate issues for a target (default: optimus-ui)
python contribute-public/contribute_public.py scout
#    -> reports/contribute-scout-<stamp>.md ; you pick ONE issue,
#    confirm it is still unassigned, and proceed manually.

# 2. ORACLE - draft the failing test + RCA for the chosen issue
python contribute-public/contribute_public.py oracle \
  --issue-url https://github.com/openng-org/optimus-ui/issues/N \
  --output run
#    -> run/issue.json, run/rca.md, run/oracle.json, run/test.patch
#    STOPS here if the issue is not verifiable by a unit test.

# 3. REPRODUCE - clone the target at main, apply test.patch, run the
#    target test command. It must FAIL with the expected symptom.
#    (In CI this is part of the contribute job; locally:)
git clone https://github.com/openng-org/optimus-ui.git /tmp/optimus
cd /tmp/optimus && git apply - <path-to-repo>/run/test.patch
#    then run the target's test command from targets.json with the new
#    spec file. It must FAIL with the expected symptom; save the output
#    as run/gate.log (the gate script does this for you in step 6).

# 4. CONTEXT - build the deterministic source bundle for the fix model
python contribute-public/contribute_public.py context \
  --repo /tmp/optimus --output run
#    -> run/context_files.json (relative imports of the oracle test +
#    RCA-mentioned files, max 10 files x 50 KB), run/base_sha.txt

# 5. FIX - second model call sees ONLY the RCA + context bundle
python contribute-public/contribute_public.py fix --input run
#    -> run/fix.json, run/fix.patch
#    REJECTED if the patch exceeds targets.json diff limits, touches a
#    blocked path, or edits its own oracle test.

# 6. GATE - red -> green proof on a fresh clone (no secrets)
#    Run from inside the target checkout; <test cmd...> is the target's
#    test command from targets.json with {spec} replaced by the oracle spec.
bash ../../contribute-public/oracle_gate.sh "$(cat run/base_sha.txt)" \
  ../run/test.patch ../run/fix.patch "<expected_symptom>" <test cmd...> \
  | tee ../run/gate.log
#    PASS requires: test fails BEFORE the fix for the reported symptom,
#    passes AFTER, and the fix never touches the test file.

# 7. REVIEW - adversarial second pass, opposite position
python contribute-public/contribute_public.py review --input run
#    -> run/review.md, run/review.json ; STOPS if verdict is "refute".

# 8. REPORT - assemble the evidence bundle
python contribute-public/contribute_public.py report --input run
#    -> run/evidence.md : gate log, RCA, review, patches, and the human
#    checklist. Refuses to run unless the gate PASSED.
```

In CI the same sequence runs in `.github/workflows/contribute-public.yml`:
scout on a weekday schedule (STOPs after the summary), and the full
oracle->report chain only when you dispatch it with an `issue_url` +
`target_id`. The job has `permissions: contents: read` and holds no token
capable of writing to the target repository.

## Why each part exists

- **Scout ranks, it does not choose.** It surfaces unassigned,
  low-comment issues (noisy threads are filtered) but a human picks the
  target issue — automated issue selection is where contribution bots
  earn their bad reputation.
- **Oracle before fix.** A test written by the same model call that
  writes the fix can be tuned to whatever the fix happens to do
  (green-by-construction). Writing the failing test first, from the
  issue text alone, pins the goal before any code is seen.
- **Red before green.** The gate fails the pipeline unless the test
  fails on unpatched `main` *for the reported symptom* — this catches
  both stale issues (already fixed) and tests that fail for unrelated
  reasons (missing dependency, typo).
- **Fix sees only the context bundle.** Relative imports of the oracle
  test plus RCA-mentioned files, capped and deterministic. The model
  never roams the repo, so it cannot "fix" unrelated code it happened to
  notice.
- **Patch policy is code, not a promise.** Diff limits, blocked paths,
  and test-file independence are enforced by `verify_patch()` /
  `check_fix_independence()` before anything is applied — the model
  cannot opt out of its own constraints.
- **Adversarial review from the opposite position.** A second call is
  told to REFUTE the fix, not approve it. Same model family, but the
  prompt makes blind spots collide rather than align.
- **The human gate.** `evidence.md` ends in a checklist: defend every
  line, hand-run the target's full test suite, open the PR from your
  fork as yourself, disclose AI assistance. The pipeline produces
  evidence; it never publishes.
