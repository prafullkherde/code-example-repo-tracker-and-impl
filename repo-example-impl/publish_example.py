"""Safely add a generated example and index entry to the code-examples repo."""

import argparse
import json
import re
import shutil
from datetime import date, datetime, timezone
from pathlib import Path


ALLOWED_FILES_BY_LANGUAGE = {
    "Python": {
        "README.md",
        "src/example.py",
        "tests/__init__.py",
        "tests/test_example.py",
        "source.json",
    },
    "Java": {
        "README.md",
        "src/Main.java",
        "tests/ExampleTest.java",
        "source.json",
    },
}
ALLOWED_FILES = ALLOWED_FILES_BY_LANGUAGE["Python"]
DESTINATION_PATTERN = re.compile(
    r"examples/\d{4}-\d{2}-\d{2}-(?:[01]\d|2[0-3])-[0-5]\d/"
    r"[a-z0-9]+(?:-[a-z0-9]+)*"
)


def publish(input_dir, repository_dir):
    input_dir = Path(input_dir).resolve()
    repository_dir = Path(repository_dir).resolve()
    source_record_path = input_dir / "source.json"
    try:
        record = json.loads(source_record_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"Invalid generated source metadata: {error}") from error

    language = record.get("language")
    allowed_files = ALLOWED_FILES_BY_LANGUAGE.get(
        language,
        ALLOWED_FILES if language is None else None,
    )
    if allowed_files is None:
        raise ValueError("Generated source metadata has an unsupported language")

    directory = record.get("directory")
    if not isinstance(directory, str) or not DESTINATION_PATTERN.fullmatch(directory):
        raise ValueError("Generated destination must be a dated examples/ path")
    try:
        target_day = date.fromisoformat(record["date"])
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError("Generated metadata must contain a valid ISO date") from error
    directory_date = directory.split("/", 2)[1][:10]
    if directory_date != target_day.isoformat():
        raise ValueError("Generated destination date does not match its metadata")
    source_dir = input_dir
    destination = (repository_dir / directory).resolve()
    if not destination.is_relative_to(repository_dir):
        raise ValueError("Generated destination escapes the code-examples repository")
    if destination.exists():
        for relative_path in allowed_files:
            existing = destination / relative_path
            incoming = source_dir / relative_path
            if (
                not existing.is_file()
                or existing.is_symlink()
                or not incoming.is_file()
                or existing.read_bytes() != incoming.read_bytes()
            ):
                raise ValueError(
                    f"Refusing to overwrite an existing example: {directory}"
                )
        update_index(repository_dir / "README.md", record)
        print(f"Confirmed existing publish {directory}")
        return

    if any(path.is_symlink() for path in source_dir.rglob("*")):
        raise ValueError("Generated output must not contain symbolic links")
    for relative_path in allowed_files:
        source = source_dir / relative_path
        if source.is_symlink() or not source.is_file():
            raise ValueError(f"Generated output is missing a regular file: {relative_path}")
    actual_files = {
        str(path.relative_to(source_dir))
        for path in source_dir.rglob("*")
        if path.is_file()
    }
    if actual_files != allowed_files:
        raise ValueError("Generated output contains unexpected or missing files")

    destination.mkdir(parents=True, exist_ok=True)
    for relative_path in allowed_files:
        target = destination / relative_path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source_dir / relative_path, target)
    update_index(repository_dir / "README.md", record)
    print(f"Published {directory}")


def update_index(readme_path, record):
    title = (
        record.get("lesson_title")
        or record.get("example", {}).get("title")
        or "Daily code example"
    )
    level = record.get("learning_level") or "Learning example"
    directory = record["directory"]
    try:
        generated_at = datetime.fromisoformat(record["generated_at"])
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError("Generated metadata must contain a valid generated_at timestamp") from error
    if generated_at.tzinfo is None:
        raise ValueError("Generated timestamp must include a timezone")
    time_label = generated_at.astimezone(timezone.utc).strftime("%H:%M UTC")
    link = (
        f"- [{record['date']} {time_label} — {title} ({level})]"
        f"({directory}/README.md)"
    )
    content = readme_path.read_text(encoding="utf-8") if readme_path.exists() else (
        "# Code examples\n\nSmall, well-documented, tested code examples "
        "built from daily repository discoveries.\n"
    )
    content = content.replace(
        "YYYY-MM-DD-HH-MM-SS-microseconds-AM-UTC/",
        "YYYY-MM-DD-HH-MM/",
    ).replace("└── YYYY-MM-DD/", "└── YYYY-MM-DD-HH-MM/").replace(
        "<repository-and-concept>", "<lesson-concept>"
    )
    heading = "## Daily examples"
    if heading not in content:
        content = content.rstrip() + "\n\n" + heading + "\n"
    lines = content.splitlines()
    relative_link = f"]({directory}/README.md)"
    lines = [line for line in lines if relative_link not in line]
    heading_index = lines.index(heading)
    insert_at = heading_index + 1
    while insert_at < len(lines) and not lines[insert_at].startswith("## "):
        insert_at += 1
    lines.insert(insert_at, link)
    readme_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", required=True)
    parser.add_argument("--repository-dir", required=True)
    args = parser.parse_args()
    publish(args.input_dir, args.repository_dir)


if __name__ == "__main__":
    main()
