"""Generate one safe Python lesson from a track syllabus and publish its state."""

import argparse
import ast
import json
import os
import re
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo


GROQ_API = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "openai/gpt-oss-120b"
LOCAL_TIMEZONE = ZoneInfo("Asia/Kolkata")
FORBIDDEN_IMPORTS = {
    "ctypes", "importlib", "multiprocessing", "os", "pathlib", "pickle",
    "pty", "resource", "shutil", "signal", "socket", "subprocess", "sys",
    "tempfile", "urllib", "webbrowser",
}
FORBIDDEN_CALLS = {
    "__import__", "compile", "eval", "exec", "getattr", "globals", "input",
    "locals", "open", "setattr", "vars",
}


def load_topics(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    topics = data.get("lessons", data.get("topics", []))
    if not isinstance(topics, list):
        raise ValueError("Syllabus must contain a lessons or topics list")
    return [topic for topic in topics if isinstance(topic, dict) and topic.get("id")]


def load_state(path):
    target = Path(path)
    if not target.exists():
        return {"schema_version": 1, "used_topics": []}
    data = json.loads(target.read_text(encoding="utf-8"))
    used = data.get("used_topics", [])
    if not isinstance(used, list) or not all(isinstance(item, str) for item in used):
        raise ValueError("State used_topics must be a list of strings")
    return data


def choose_topic(topics, state):
    used = set(state.get("used_topics", []))
    for topic in topics:
        if topic["id"] not in used:
            return topic
    raise RuntimeError("No unused syllabus topics remain")


def request_groq(topic, collection):
    api_key = os.environ.get("GROQ_API_KEY_FOR_CODE_EXAMPLES")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY_FOR_CODE_EXAMPLES is required")
    prompt = {
        "collection": collection,
        "topic": topic,
        "requirements": [
            "Create a small original Python 3.12, standard-library-only lesson.",
            "Use fixture data; do not use network, filesystem, subprocesses, secrets, or model calls.",
            "Return JSON with readme, implementation, tests, and case_study strings.",
            "The implementation must expose a focused public function and the tests must use unittest.",
            "The README must include Problem to solve, Mental model, Code map, Run, Validation, Trade-offs, and Limitations.",
            "The case study must include Problem, Context, Decision, Implementation, Validation, Trade-offs, and Limitations.",
        ],
    }
    body = json.dumps({
        "model": GROQ_MODEL,
        "temperature": 0.2,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": "You create safe, runnable educational code."},
            {"role": "user", "content": json.dumps(prompt)},
        ],
        "max_tokens": 3000,
    }).encode()
    request = urllib.request.Request(
        GROQ_API,
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=90) as response:
                result = json.loads(response.read().decode("utf-8"))
            content = result["choices"][0]["message"]["content"]
            return json.loads(content)
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, KeyError, json.JSONDecodeError) as error:
            if attempt == 2:
                raise RuntimeError(f"Groq generation failed: {error}") from error
            retry_after = 2
            if isinstance(error, urllib.error.HTTPError):
                retry_after = min(int(error.headers.get("Retry-After", "2")), 60)
            time.sleep(retry_after)
    raise AssertionError("unreachable")


def validate_python(source):
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names = [alias.name.split(".")[0] for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            names = [node.module.split(".")[0]] if node.module else []
        else:
            names = []
        forbidden = set(names) & FORBIDDEN_IMPORTS
        if forbidden:
            raise ValueError(f"Forbidden import: {sorted(forbidden)[0]}")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in FORBIDDEN_CALLS:
                raise ValueError(f"Forbidden call: {node.func.id}")


def validate_generated(generated):
    required = {"readme", "implementation", "tests", "case_study"}
    if set(generated) != required or not all(isinstance(generated[key], str) for key in required):
        raise ValueError("Generated lesson must contain exactly readme, implementation, tests, case_study")
    validate_python(generated["implementation"])
    validate_python(generated["tests"])
    if "import unittest" not in generated["tests"]:
        raise ValueError("Generated tests must use unittest")
    for key in required:
        if not generated[key].strip():
            raise ValueError(f"Generated {key} is empty")


def slug(value):
    value = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return value[:80].rstrip("-") or "lesson"


def write_lesson(output_dir, collection, topic, generated):
    now = datetime.now(LOCAL_TIMEZONE)
    folder = f"{now:%Y-%m-%d-%H-%M}/{slug(topic['id'])}"
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    files = {
        "README.md": generated["readme"],
        "src/example.py": generated["implementation"],
        "tests/__init__.py": "",
        "tests/test_example.py": generated["tests"],
        "case-study.md": generated["case_study"],
    }
    for relative, content in files.items():
        target = output / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content.rstrip() + "\n", encoding="utf-8")
    metadata = {
        "schema_version": 1,
        "language": "Python",
        "collection": collection,
        "topic_id": topic["id"],
        "topic_title": topic["title"],
        "status": topic.get("status", "runnable"),
        "date": now.date().isoformat(),
        "generated_at": now.isoformat(),
        "directory": f"{collection}/{folder}",
        "lesson_title": topic["title"],
        "learning_level": f"{collection.title()} - conceptual",
    }
    (output / "source.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")


def generate(args):
    topics = load_topics(args.syllabus)
    state = load_state(args.state)
    topic = choose_topic(topics, state)
    generated = request_groq(topic, args.collection)
    validate_generated(generated)
    write_lesson(args.output_dir, args.collection, topic, generated)


def publish(args):
    state_path = Path(args.state)
    state = load_state(state_path)
    record = json.loads((Path(args.input_dir) / "source.json").read_text(encoding="utf-8"))
    topic_id = record.get("topic_id")
    if not isinstance(topic_id, str):
        raise ValueError("Generated metadata is missing topic_id")
    used = state.setdefault("used_topics", [])
    if topic_id not in used:
        used.append(topic_id)
    state["last_successful_run"] = record["generated_at"]
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("generate", "publish"))
    parser.add_argument("--collection", required=True)
    parser.add_argument("--syllabus", required=True)
    parser.add_argument("--state", required=True)
    parser.add_argument("--output-dir", default="generated-catalog-lesson")
    parser.add_argument("--input-dir", default="generated-catalog-lesson")
    args = parser.parse_args()
    generate(args) if args.command == "generate" else publish(args)


if __name__ == "__main__":
    main()
