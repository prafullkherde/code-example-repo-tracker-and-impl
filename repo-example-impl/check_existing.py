"""Skip generation when the selected upstream example is already implemented."""

import argparse
import json
import os
from datetime import date
from pathlib import Path

from daily_example import choose_candidate, is_implemented


def should_generate(report_path, examples_dir, target_day):
    report_path = Path(report_path)
    try:
        report = json.loads(report_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise RuntimeError(
            f"Unable to read Phase 1 JSON report at {report_path}: {error}"
        ) from error

    candidate = choose_candidate(report, target_day)
    if candidate is None:
        return False, "Phase 1 report has no selected examples with source files"
    if is_implemented(candidate, examples_dir, target_day):
        repository = candidate["repository"]["full_name"]
        example_path = candidate["example"]["path"]
        return False, f"Already implemented: {repository}/{example_path}"
    return True, f"Not yet implemented: {candidate['repository']['full_name']}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", default="reports/latest.json")
    parser.add_argument("--examples-dir", required=True)
    parser.add_argument("--date", type=date.fromisoformat, default=date.today())
    args = parser.parse_args()

    generate, message = should_generate(args.report, args.examples_dir, args.date)
    print(message)
    output_path = os.environ.get("GITHUB_OUTPUT")
    if output_path:
        with open(output_path, "a", encoding="utf-8") as output:
            output.write(f"should_generate={str(generate).lower()}\n")


if __name__ == "__main__":
    main()
