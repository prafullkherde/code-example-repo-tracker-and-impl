"""Report Java/Python curated and platform syllabus coverage."""

import argparse
import json
from collections import Counter
from pathlib import Path


def topic_ids(catalog_path, key):
    data = json.loads(Path(catalog_path).read_text(encoding="utf-8"))
    return [item["id"] for item in data[key]]


def published_topic_ids(destination):
    found = []
    for path in Path(destination).rglob("source.json"):
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        topic = record.get("topic")
        if isinstance(topic, dict) and isinstance(topic.get("id"), str):
            found.append(topic["id"])
    return Counter(found)


def build_report(destination, catalogs):
    published = published_topic_ids(destination)
    report = {}
    for name, (path, key) in catalogs.items():
        ids = topic_ids(path, key)
        covered = [topic_id for topic_id in ids if published[topic_id]]
        report[name] = {
            "catalog_size": len(ids),
            "covered": len(covered),
            "coverage_percent": round(len(covered) / len(ids) * 100, 1) if ids else 0.0,
            "covered_topics": covered,
            "missing_topics": [topic_id for topic_id in ids if not published[topic_id]],
        }
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--destination", required=True)
    parser.add_argument("--framework-catalog", required=True)
    parser.add_argument("--platform-catalog", required=True)
    args = parser.parse_args()
    print(json.dumps(build_report(
        args.destination,
        {
            "java-python-frameworks": (args.framework_catalog, "topics"),
            "docker-kubernetes": (args.platform_catalog, "topics"),
        },
    ), indent=2))


if __name__ == "__main__":
    main()
