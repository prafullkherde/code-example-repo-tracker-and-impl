"""Safely add a generated example and index entry to the code-examples repo."""

import argparse
import json
import re
import shutil
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo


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
    "TypeScript": {
        "README.md",
        "package.json",
        "src/index.ts",
        "tests/index.test.ts",
        "case-study.md",
        "source.json",
    },
}
TRACK_COLLECTIONS = {"ai-lessons", "architecture-lessons", "platform-lessons"}
ALLOWED_FILES = ALLOWED_FILES_BY_LANGUAGE["Python"]
DESTINATION_PATTERN = re.compile(
    r"(?:examples|ui-lessons|ai-lessons|architecture-lessons|platform-lessons|roadmap-lessons)/"
    r"(?:[a-z0-9]+/)?"
    r"\d{4}-\d{2}-\d{2}-(?:[01]\d|2[0-3])-[0-5]\d/"
    r"[a-z0-9]+(?:-[a-z0-9]+)*"
)
LOCAL_TIMEZONE = ZoneInfo("Asia/Kolkata")
TIMEZONE_NOTE = "**All times are in India Standard Time (IST, Asia/Kolkata).**"


def publish(input_dir, repository_dir):
    input_dir = Path(input_dir).resolve()
    repository_dir = Path(repository_dir).resolve()
    source_record_path = input_dir / "source.json"
    try:
        record = json.loads(source_record_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"Invalid generated source metadata: {error}") from error
    if not isinstance(record, dict):
        raise ValueError("Generated source metadata must be a JSON object")

    language = record.get("language")
    if language is None:
        allowed_files = ALLOWED_FILES
    elif isinstance(language, str) and language in ALLOWED_FILES_BY_LANGUAGE:
        allowed_files = ALLOWED_FILES_BY_LANGUAGE[language]
    else:
        raise ValueError("Generated source metadata has an unsupported language")

    collection = record.get("collection", "examples")
    if not isinstance(collection, str) or collection not in {
        "examples",
        "ui-lessons",
        "ai-lessons",
        "architecture-lessons",
        "platform-lessons",
        "roadmap-lessons",
    }:
        raise ValueError("Generated source metadata has an unsupported collection")
    directory = record.get("directory")
    if not isinstance(directory, str) or not DESTINATION_PATTERN.fullmatch(directory):
        raise ValueError(
            "Generated destination must be a dated examples or lesson collection path"
        )
    if not directory.startswith(f"{collection}/"):
        raise ValueError("Generated destination does not match its collection")
    if collection in TRACK_COLLECTIONS and language == "Python":
        allowed_files = ALLOWED_FILES | {"case-study.md"}
    try:
        target_day = date.fromisoformat(record["date"])
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError("Generated metadata must contain a valid ISO date") from error
    directory_parts = directory.split("/")
    date_part = next(
        (part for part in directory_parts if re.fullmatch(r"\d{4}-\d{2}-\d{2}-\d{2}-\d{2}", part)),
        None,
    )
    directory_date = date_part[:10] if date_part else ""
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
    time_label = generated_at.astimezone(LOCAL_TIMEZONE).strftime("%H:%M")
    link = (
        f"- [{record['date']} {time_label} — {title} ({level})]"
        f"({directory}/README.md)"
    )
    collection = record.get("collection", "examples")
    content = readme_path.read_text(encoding="utf-8") if readme_path.exists() else (
        "# Code examples\n\n"
        f"{TIMEZONE_NOTE}\n\nSmall, well-documented, tested code examples "
        "built from daily repository discoveries.\n"
    )
    if TIMEZONE_NOTE not in content:
        title_end = content.find("\n")
        if title_end >= 0:
            content = (
                content[:title_end + 1]
                + "\n"
                + TIMEZONE_NOTE
                + content[title_end + 1:]
            )
    content = content.replace(
        "YYYY-MM-DD-HH-MM-SS-microseconds-AM-UTC/",
        "YYYY-MM-DD-HH-MM/",
    ).replace("└── YYYY-MM-DD/", "└── YYYY-MM-DD-HH-MM/").replace(
        "<repository-and-concept>", "<lesson-concept>"
    )
    if collection == "roadmap-lessons":
        content = _add_roadmap_folder_structure(content)
    heading = {
        "roadmap-lessons": "## Roadmap lessons",
        "ui-lessons": "## UI lessons",
        "ai-lessons": "## AI lessons",
        "architecture-lessons": "## Architecture lessons",
        "platform-lessons": "## Platform lessons",
    }.get(collection, "## AI and other examples")
    if heading not in content:
        lines = content.splitlines()
        folder_heading = "## Folder structure"
        insert_at = (
            lines.index(folder_heading)
            if folder_heading in lines
            else len(lines)
        )
        lines[insert_at:insert_at] = [heading, ""]
        content = "\n".join(lines)
    lines = content.splitlines()
    relative_link = f"]({directory}/README.md)"
    lines = [line for line in lines if relative_link not in line]
    heading_index = lines.index(heading)
    insert_at = heading_index + 1
    while insert_at < len(lines) and not lines[insert_at].startswith("## "):
        insert_at += 1
    lines.insert(insert_at, link)
    readme_path.write_text(
        _order_collection_sections("\n".join(lines).rstrip() + "\n"),
        encoding="utf-8",
    )


def _order_collection_sections(content):
    desired = [
        "## UI lessons",
        "## AI lessons",
        "## Architecture lessons",
        "## Platform lessons",
        "## Roadmap lessons",
        "## AI and other examples",
    ]
    lines = content.splitlines()
    headings = {
        heading: index
        for index, heading in enumerate(lines)
        if heading in desired
    }
    if len(headings) < 2:
        return content
    blocks = {}
    for heading, start in headings.items():
        end = next(
            (
                index for index in range(start + 1, len(lines))
                if lines[index].startswith("## ")
            ),
            len(lines),
        )
        blocks[heading] = lines[start:end]
    remove = {
        index
        for heading, start in headings.items()
        for index in range(start, start + len(blocks[heading]))
    }
    remaining = [line for index, line in enumerate(lines) if index not in remove]
    insert_at = next(
        (index for index, line in enumerate(remaining) if line.startswith("## ")),
        len(remaining),
    )
    ordered = []
    for heading in desired:
        if heading in blocks:
            ordered.extend(blocks[heading])
    remaining[insert_at:insert_at] = ordered
    return "\n".join(remaining).rstrip() + "\n"


def _add_roadmap_folder_structure(content):
    heading = "## Folder structure"
    if heading not in content:
        return content
    heading_index = content.index(heading)
    code_start = content.find("```text", heading_index)
    code_end = content.find("```", code_start + len("```text"))
    if code_start == -1 or code_end == -1:
        return content
    tree = content[code_start:code_end]
    if "roadmap-lessons/" in tree:
        if tree.endswith("\n"):
            return content
        return content[:code_end] + "\n" + content[code_end:]
    addition = (
        "\n\nroadmap-lessons/\n"
        "└── YYYY-MM-DD-HH-MM/\n"
        "    └── <language>-<lesson-concept>/\n"
        "        ├── README.md\n"
        "        ├── source.json\n"
        "        ├── implementation source\n"
        "        └── tests\n"
    )
    return content[:code_end] + addition + content[code_end:]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", required=True)
    parser.add_argument("--repository-dir", required=True)
    args = parser.parse_args()
    publish(args.input_dir, args.repository_dir)


if __name__ == "__main__":
    main()
