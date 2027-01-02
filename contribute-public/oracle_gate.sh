#!/usr/bin/env bash
# Step 8 red -> green oracle gate.
#
# A fix proves nothing unless its oracle test fails for the reported reason
# before the fix and passes after it. This script verifies exactly that, plus
# that the fix never edits the oracle test file.
#
# usage: oracle_gate.sh <base_sha> <test.patch> <fix.patch> <symptom> <test cmd...>
# All paths must be absolute. Run from the target repository checkout.
# Keep this script in this repository, outside the target checkout.
set -euo pipefail

base=$1; test_patch=$(realpath "$2"); fix_patch=$(realpath "$3"); symptom=$4; shift 4

git checkout -q --detach "$base"
git apply --index "$test_patch"
if out=$("$@" 2>&1); then
  echo "REJECT: test passes without the fix"; exit 1
fi
if ! grep -qF -- "$symptom" <<<"$out"; then
  echo "REJECT: failed for a different reason"; echo "expected symptom: $symptom"; exit 1
fi

# why: a fix that edits its own oracle proves nothing
both=$(comm -12 <(git apply --numstat "$test_patch" | cut -f3 | sort) \
                <(git apply --numstat "$fix_patch" | cut -f3 | sort))
if [[ -n $both ]]; then
  echo "REJECT: fix edits the test: $both"; exit 1
fi

git apply --index "$fix_patch"
"$@"
echo "PASS: red before, green after"
