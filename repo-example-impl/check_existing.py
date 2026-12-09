"""Skip generation when the selected upstream example is already implemented."""

import argparse
import json
import os
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from daily_example import is_implemented, no_candidate_warning, selected_candidates

LOCAL_TIMEZONE = ZoneInfo("Asia/Kolkata")


def should_generate(report_path, examples_dir, target_day):
    report_path = Path(report_path)
    try:
        report = json.loads(report_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise RuntimeError(
            f"Unable to read Phase 1 JSON report at {report_path}: {error}"
        ) from error

    generated_at = report.get("generated_at")
    try:
        timestamp = datetime.fromisoformat(generated_at)
        report_day = (
            timestamp.astimezone(LOCAL_TIMEZONE).date()
            if timestamp.tzinfo is not None
            else None
        )
    except (TypeError, ValueError):
        report_day = None
    if report_day != target_day:
        return (
            False,
            f"WARNING: No repo to implement today. The latest finder report is stale "
            f"(generated_at={generated_at!r}); run the repo finder first.",
            None,
        )

    candidates = []
    report_candidates = selected_candidates(report)
    for index, candidate in enumerate(report_candidates):
        if not is_implemented(candidate, examples_dir):
            candidates.append((index, candidate))

    if not candidates:
        all_candidates = report_candidates
        if all_candidates:
            completed = "; ".join(
                f"{item['level'].get('name', 'unnamed level')}: "
                f"{item['repository']['full_name']}/{item['example']['path']}"
                for item in all_candidates
            )
            message = (
                f"WARNING: No fresh implementation candidates. All "
                f"{len(all_candidates)} selected example(s) are already implemented: "
                f"{completed}"
            )
        else:
            message = no_candidate_warning(report)
        return False, message, None

    index, candidate = candidates[0]
    return (
        True,
        f"Selected next unimplemented example ({len(candidates)} remain): "
        f"{candidate['repository']['full_name']}/{candidate['example']['path']}",
        index,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", default="reports/latest.json")
    parser.add_argument("--examples-dir", required=True)
    parser.add_argument(
        "--date",
        type=date.fromisoformat,
        default=datetime.now(LOCAL_TIMEZONE).date(),
    )
    args = parser.parse_args()

    generate, message, candidate_index = should_generate(
        args.report, args.examples_dir, args.date
    )
    print(message)
    output_path = os.environ.get("GITHUB_OUTPUT")
    if output_path:
        with open(output_path, "a", encoding="utf-8") as output:
            output.write(f"should_generate={str(generate).lower()}\n")
            if candidate_index is not None:
                output.write(f"candidate_index={candidate_index}\n")


if __name__ == "__main__":
    main()
