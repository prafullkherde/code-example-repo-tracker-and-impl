"""Report lesson coverage against the UI, AI, and architecture catalogs."""

import argparse
import json
from collections import Counter
from pathlib import Path


def load_ids(catalog_path):
    catalog = json.loads(Path(catalog_path).read_text(encoding="utf-8"))
    return [lesson["id"] for lesson in catalog["lessons"]]


def published_topic_ids(destination):
    topic_ids = []
    for metadata in Path(destination).rglob("source.json"):
        try:
            record = json.loads(metadata.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        topic = record.get("topic", {})
        if isinstance(topic, dict) and isinstance(topic.get("id"), str):
            topic_ids.append(topic["id"])
    return Counter(topic_ids)


def build_report(destination, catalogs):
    published = published_topic_ids(destination)
    report = {}
    for name, catalog in catalogs.items():
        ids = load_ids(catalog)
        covered = [topic_id for topic_id in ids if published[topic_id]]
        report[name] = {
            "catalog_size": len(ids),
            "covered": len(covered),
            "coverage_percent": round((len(covered) / len(ids)) * 100, 1) if ids else 0.0,
            "covered_topics": covered,
            "missing_topics": [topic_id for topic_id in ids if not published[topic_id]],
        }
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--destination", required=True)
    parser.add_argument("--ui-catalog", required=True)
    parser.add_argument("--ai-catalog", required=True)
    parser.add_argument("--architecture-catalog", required=True)
    args = parser.parse_args()
    report = build_report(
        args.destination,
        {
            "ui": args.ui_catalog,
            "ai": args.ai_catalog,
            "architecture": args.architecture_catalog,
        },
    )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
