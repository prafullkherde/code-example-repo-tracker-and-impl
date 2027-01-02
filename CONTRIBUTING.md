# Contributing

Thanks for helping improve the learning catalog.

## Before opening a pull request

1. Read the README for the subproject you are changing.
2. Keep generated lessons small, runnable, and honest about their limitations.
3. Do not include secrets, live credentials, or unnecessary network calls.
4. Run the matching offline test suite:

```bash
cd repo-finder && python -m unittest -v
cd ../repo-example-impl && python -m unittest -v
cd server-code-impl && python -m unittest -v
```

For the Step 8 external-contribution pipeline:

```bash
cd contribute-public
python -m unittest -v
```

For UI workflow changes:

```bash
cd repo-example-impl/ui-code-impl
python -m unittest -v
```

## Pull requests

- Open a pull request against `main`; do not commit directly to the default
  branch.
- Describe the learner outcome, validation performed, and any known
  limitations.
- Keep unrelated refactors out of the change.
- Documentation-only changes should still update links and commands when
  behavior or repository paths change.

Generated lesson code is tested in a separate, secret-free workflow before it
can be published. A passing structural check is not evidence of production
framework behavior; use a real framework capstone when that behavior is part
of the learning goal.
