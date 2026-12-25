# Agent guide

## Project map

- `repo-finder/` discovers examples and publishes the versioned report in
  `reports/`.
- `repo-example-impl/` turns that report into original Python lessons for
  `prafullkherde/code-examples`. Its entry points are `check_existing.py`,
  `daily_example.py`, and `publish_example.py`.
- `repo-example-impl/server-code-impl/` independently generates Java or Python
  syllabus lessons. `daily_server_code_example.py` selects topics, validates
  generated lessons, and updates the no-repeat tracker.
- `.github/workflows/` contains the three workflow entry points. Step 2 starts
  after a successful Step 1 run; Step 3 is independent.

Read the relevant subproject README before changing its workflow. Keep changes
within that workflow's generator, publisher, tests, and documentation unless
the task requires a broader change.

## Local checks

Run the matching test suite from its subproject:

```bash
cd repo-finder && python -m unittest -v
cd repo-example-impl && python -m unittest -v
cd repo-example-impl/server-code-impl && python -m unittest -v
```

Generated lesson code is untrusted: its tests run in a separate job without
secrets, and publishing must remain gated on those tests passing. Both lesson
generators use `Asia/Kolkata` for published folder names and index timestamps;
workflow schedules may use a different explicit timezone.
