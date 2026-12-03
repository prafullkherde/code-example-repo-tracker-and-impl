"""Discover one small, maintained example repository for each learning level."""

import json
import math
import os
import re
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import tomllib


ROOT = Path(__file__).resolve().parent
API_URL = "https://api.github.com"
CONFIG_PATH = ROOT / "learning_levels.json"
STATE_PATH = ROOT / "tracker_state.json"
REPORTS_DIR = ROOT / "reports"
TEST_DIRECTORY_NAMES = {"test", "tests", "__tests__", "spec", "specs"}
MANIFEST_NAMES = ("requirements.txt", "package.json", "pom.xml", "Cargo.toml", "go.mod")
REQUEST_TIMEOUT_SECONDS = 30


class GitHubAPIError(RuntimeError):
    """An HTTP error returned by GitHub's API."""

    def __init__(self, status_code, url):
        super().__init__(f"GitHub API returned HTTP {status_code} for {url}")
        self.status_code = status_code


def _open_text(url, accept):
    headers = {"Accept": accept, "User-Agent": "code-example-repo-tracker"}
    token = os.environ.get("GITHUB_TOKEN")
    if token and urllib.parse.urlsplit(url).hostname == "api.github.com":
        headers["Authorization"] = f"Bearer {token}"

    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
            return response.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        if urllib.parse.urlsplit(url).hostname == "api.github.com":
            raise GitHubAPIError(error.code, url) from error
        raise RuntimeError(f"HTTP {error.code} while fetching {url}") from error
    except urllib.error.URLError as error:
        raise RuntimeError(f"Unable to fetch {url}: {error.reason}") from error


def github_api(path, params=None):
    query = f"?{urllib.parse.urlencode(params)}" if params else ""
    url = f"{API_URL}{path}{query}"
    return json.loads(_open_text(url, "application/vnd.github+json"))


def fetch_manifest(url):
    if not url:
        raise ValueError("The dependency manifest has no download URL")
    return _open_text(url, "text/plain")


def build_query(query_fragment, config, today):
    pushed_after = today - timedelta(days=config["max_age_days"])
    return (
        f"{query_fragment} stars:>{config['min_stars']} "
        f"pushed:>{pushed_after.isoformat()} archived:false"
    )


def discover(level, config, today):
    repositories = {}
    for query_fragment in level["queries"]:
        response = github_api(
            "/search/repositories",
            {
                "q": build_query(query_fragment, config, today),
                "sort": "stars",
                "order": "desc",
                "per_page": config["per_query"],
            },
        )
        for repository in response.get("items", []):
            repositories.setdefault(repository["full_name"], repository)
        time.sleep(config["search_pause_seconds"])

    return sorted(
        repositories.values(),
        key=lambda repository: (-repository["stargazers_count"], repository["full_name"]),
    )


def has_tests(directory_listing):
    for entry in directory_listing:
        name = entry["name"].lower()
        if name in TEST_DIRECTORY_NAMES or name.startswith("test_"):
            return True
    return False


def tests_present(full_name, root_listing, fetch=github_api):
    if has_tests(root_listing):
        return True
    if any(entry["name"] == "src" and entry["type"] == "dir" for entry in root_listing):
        return has_tests(fetch(f"/repos/{full_name}/contents/src"))
    return False


def readme_size(directory_listing):
    return max(
        (
            entry["size"]
            for entry in directory_listing
            if entry["name"].lower().startswith("readme")
        ),
        default=0,
    )


def count_dependencies(manifest_name, content):
    if manifest_name == "requirements.txt":
        return sum(
            1
            for line in content.splitlines()
            if line.strip()
            and not line.lstrip().startswith(("#", "-"))
        )
    if manifest_name == "package.json":
        package = json.loads(content)
        return len(package.get("dependencies", {}))
    if manifest_name == "pom.xml":
        root = ET.fromstring(content)
        return sum(1 for element in root.iter() if element.tag.rsplit("}", 1)[-1] == "dependency")
    if manifest_name == "Cargo.toml":
        cargo = tomllib.loads(content)
        return len(cargo.get("dependencies", {}))
    if manifest_name == "go.mod":
        dependencies = set()
        in_require_block = False
        for line in content.splitlines():
            line = line.split("//", 1)[0].strip()
            if not line:
                continue
            if line.startswith("require ("):
                in_require_block = True
                continue
            if in_require_block and line == ")":
                in_require_block = False
                continue
            if in_require_block:
                parts = line.split()
                if len(parts) >= 2:
                    dependencies.add(parts[0])
            elif line.startswith("require "):
                parts = line.split()
                if len(parts) >= 3:
                    dependencies.add(parts[1])
        return len(dependencies)
    raise ValueError(f"Unsupported dependency manifest: {manifest_name}")


def manifest_dependencies(directory_listing, fetch=fetch_manifest):
    """Return zero without a manifest, or the parsed direct dependency count."""
    entries = {entry["name"]: entry for entry in directory_listing}
    for manifest_name in MANIFEST_NAMES:
        entry = entries.get(manifest_name)
        if entry:
            try:
                return count_dependencies(manifest_name, fetch(entry.get("download_url")))
            except (json.JSONDecodeError, ET.ParseError, ValueError):
                return None
    return 0


def inspect_repository(full_name):
    listing = github_api(f"/repos/{full_name}/contents")
    return {
        "has_tests": tests_present(full_name, listing),
        "readme_bytes": readme_size(listing),
        "dependency_count": manifest_dependencies(listing),
    }


def passes_quality_gates(repository, facts, config):
    dependency_count = facts["dependency_count"]
    return bool(
        facts["has_tests"]
        and facts["readme_bytes"] >= config["min_readme_bytes"]
        and dependency_count is not None
        and dependency_count <= config["max_dependencies"]
        and repository.get("license")
        and repository["size"] <= config["max_repository_size_kb"]
    )


def score_repository(repository, facts, star_delta, config, today):
    pushed_date = date.fromisoformat(repository["pushed_at"][:10])
    days_since_push = max(0, (today - pushed_date).days)
    score = (
        math.log10(max(repository["stargazers_count"], 1))
        + 2 * math.log10(1 + max(star_delta, 0))
        + max(0, 1 - days_since_push / config["max_age_days"])
    )
    if facts["dependency_count"] is not None:
        score += max(
            0,
            1 - facts["dependency_count"] / config["max_dependencies"],
        )
    return round(score, 3)


def pick_for_level(level, config, state, today):
    candidates = [
        repository
        for repository in discover(level, config, today)
        if repository["full_name"] not in state["picked_repositories"]
    ]
    best = None

    for repository in candidates[: config["inspect_limit"]]:
        name = repository["full_name"]
        current_stars = repository["stargazers_count"]
        previous_stars = state["last_seen_stars"].get(name, current_stars)
        star_delta = max(0, current_stars - previous_stars)
        state["last_seen_stars"][name] = current_stars

        try:
            facts = inspect_repository(name)
        except GitHubAPIError as error:
            if error.status_code == 404:
                continue
            raise

        if not passes_quality_gates(repository, facts, config):
            continue

        candidate = {
            "repository": repository,
            "facts": facts,
            "star_delta": star_delta,
            "score": score_repository(repository, facts, star_delta, config, today),
        }
        candidate_name = candidate["repository"]["full_name"]
        best_name = best["repository"]["full_name"] if best else None
        if (
            best is None
            or candidate["score"] > best["score"]
            or (candidate["score"] == best["score"] and candidate_name < best_name)
        ):
            best = candidate

    return best


def _markdown_text(value):
    text = " ".join(str(value or "").split())
    return re.sub(r"([\\`*_{}\[\]()#+.!|>])", r"\\\1", text)


def render_report(report_date, picks):
    lines = [
        f"# Example repositories — {report_date}",
        "",
        "| Learning level | Repository | Stars | Star change | Language | Dependencies | README | Score |",
        "|---|---|---:|---:|---|---:|---:|---:|",
    ]
    descriptions = []

    for level_name, pick in picks:
        if pick is None:
            lines.append(f"| {_markdown_text(level_name)} | _No repository passed the quality gates_ | | | | | | |")
            continue

        repository = pick["repository"]
        facts = pick["facts"]
        name = repository["full_name"]
        language = _markdown_text(repository.get("language") or "—")
        lines.append(
            f"| {_markdown_text(level_name)} | "
            f"[{_markdown_text(name)}]({repository['html_url']}) | "
            f"{repository['stargazers_count']} | +{pick['star_delta']} | {language} | "
            f"{facts['dependency_count']} | {facts['readme_bytes']} B | {pick['score']} |"
        )
        descriptions.append(
            f"- **{_markdown_text(name)}**: "
            f"{_markdown_text(repository.get('description') or 'No description provided.')}"
        )

    if descriptions:
        lines.extend(["", *descriptions])
    return "\n".join(lines) + "\n"


def update_report_index(index_path, report_date, picks):
    selected_names = ", ".join(
        pick["repository"]["full_name"] for _, pick in picks if pick
    ) or "none"
    day_prefix = f"- [{report_date}]"
    lines = (
        [line for line in index_path.read_text(encoding="utf-8").splitlines() if not line.startswith(day_prefix)]
        if index_path.exists()
        else ["# Report index", ""]
    )
    lines.append(f"- [{report_date}]({report_date}.md): {selected_names}")
    _write_text_atomically(index_path, "\n".join(lines) + "\n")


def _write_text_atomically(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, delete=False
    ) as temporary:
        temporary.write(content)
        temporary_path = Path(temporary.name)
    temporary_path.replace(path)


def load_state(path=STATE_PATH):
    if not path.exists():
        return {"last_seen_stars": {}, "picked_repositories": {}}
    state = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(state, dict):
        raise ValueError(f"{path} must contain a JSON object")
    if not isinstance(state.get("last_seen_stars"), dict) or not isinstance(
        state.get("picked_repositories"), dict
    ):
        raise ValueError(f"{path} is missing last_seen_stars or picked_repositories objects")
    return state


def validate_config(config):
    positive_integer_keys = (
        "max_age_days",
        "per_query",
        "inspect_limit",
        "min_readme_bytes",
        "max_dependencies",
        "max_repository_size_kb",
    )
    for key in positive_integer_keys:
        if not isinstance(config.get(key), int) or config[key] <= 0:
            raise ValueError(f"Configuration value {key!r} must be a positive integer")
    if not isinstance(config.get("min_stars"), int) or config["min_stars"] < 0:
        raise ValueError("Configuration value 'min_stars' must be a non-negative integer")
    if not isinstance(config.get("search_pause_seconds"), (int, float)) or config["search_pause_seconds"] < 0:
        raise ValueError("Configuration value 'search_pause_seconds' must be non-negative")
    levels = config.get("learning_levels")
    if not isinstance(levels, list) or not levels:
        raise ValueError("Configuration must define at least one learning level")
    names = set()
    for level in levels:
        if not isinstance(level.get("name"), str) or not level["name"].strip():
            raise ValueError("Every learning level must have a non-empty name")
        if level["name"] in names:
            raise ValueError(f"Learning level names must be unique: {level['name']}")
        if not isinstance(level.get("queries"), list) or not level["queries"]:
            raise ValueError(f"Learning level {level['name']!r} must define search queries")
        names.add(level["name"])


def run_tracker(config, state, today):
    picks = []
    for level in config["learning_levels"]:
        pick = pick_for_level(level, config, state, today)
        picks.append((level["name"], pick))
        if pick:
            state["picked_repositories"][pick["repository"]["full_name"]] = today.isoformat()
    return picks


def main():
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    validate_config(config)
    today = datetime.now(timezone.utc).date()
    report_path = REPORTS_DIR / f"{today.isoformat()}.md"
    if report_path.exists():
        print(f"{report_path.name} already exists; no report generated")
        return

    state = load_state()
    picks = run_tracker(config, state, today)
    report = render_report(today.isoformat(), picks)
    _write_text_atomically(report_path, report)
    update_report_index(REPORTS_DIR / "INDEX.md", today.isoformat(), picks)
    _write_text_atomically(STATE_PATH, json.dumps(state, indent=2, sort_keys=True) + "\n")
    print(report, end="")


if __name__ == "__main__":
    main()
