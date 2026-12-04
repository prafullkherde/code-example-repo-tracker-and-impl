"""Discover one small, maintained example repository for each learning level."""

import ast
import base64
import json
import math
import os
import re
import tempfile
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path


MIN_EXAMPLES_PER_RUN = 5
MAX_EXAMPLES_PER_RUN = 10


ROOT = Path(__file__).resolve().parent
API_URL = "https://api.github.com"
LEVELS_PATH = ROOT / "learning_levels.json"
QUALITY_GATES_PATH = ROOT / "quality_gates.json"
STATE_PATH = ROOT / "tracker_state.json"
REPORTS_DIR = ROOT.parent / "reports"
REQUEST_TIMEOUT_SECONDS = 30
MAX_HTTP_ATTEMPTS = 3
CODE_EXTENSIONS = {
    ".c", ".cc", ".cpp", ".cs", ".cxx", ".go", ".h", ".hpp", ".java", ".js",
    ".jsx", ".kt", ".php", ".py", ".rb", ".rs", ".sh", ".sql", ".swift", ".ts",
    ".tsx", ".zig",
}
TEST_FILE_MARKERS = ("test_", "_test.", ".test.", ".spec.")
IGNORED_EXAMPLE_DIRECTORY_NAMES = {
    "__tests__", "bin", "build", "dist", "node_modules", "src", "test", "tests",
    "ui", "vendor",
}
IGNORED_SOURCE_FILENAMES = {
    "build.zig", "cmakelists.txt", "makefile", "setup.py", "vitest.config.ts",
}
LANGUAGE_EXTENSIONS = {
    "c": {".c", ".h"},
    "c++": {".cc", ".cpp", ".cxx", ".h", ".hpp"},
    "go": {".go"},
    "java": {".java"},
    "javascript": {".js", ".jsx"},
    "python": {".py"},
    "rust": {".rs"},
    "typescript": {".ts", ".tsx"},
    "zig": {".zig"},
}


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
    for attempt in range(MAX_HTTP_ATTEMPTS):
        try:
            with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
                return response.read().decode("utf-8")
        except urllib.error.HTTPError as error:
            transient = error.code == 429 or 500 <= error.code < 600
            if transient and attempt < MAX_HTTP_ATTEMPTS - 1:
                time.sleep(2**attempt)
                continue
            if urllib.parse.urlsplit(url).hostname == "api.github.com":
                raise GitHubAPIError(error.code, url) from error
            raise RuntimeError(f"HTTP {error.code} while fetching {url}") from error
        except (urllib.error.URLError, TimeoutError) as error:
            if attempt < MAX_HTTP_ATTEMPTS - 1:
                time.sleep(2**attempt)
                continue
            reason = getattr(error, "reason", str(error))
            raise RuntimeError(f"Unable to fetch {url}: {reason}") from error
    raise RuntimeError(f"Unable to fetch {url} after {MAX_HTTP_ATTEMPTS} attempts")


def github_api(path, params=None):
    query = f"?{urllib.parse.urlencode(params)}" if params else ""
    url = f"{API_URL}{path}{query}"
    return json.loads(_open_text(url, "application/vnd.github+json"))


def build_query(query_fragment, config, today):
    pushed_after = today - timedelta(days=config["max_age_days"])
    return (
        f"{query_fragment} stars:>{config['min_stars']} "
        f"pushed:>{pushed_after.isoformat()} archived:false"
    )


def discover(level, gates, today, diagnostics=None):
    repositories = {}
    for query_fragment in level["queries"]:
        try:
            response = github_api(
                "/search/repositories",
                {
                    "q": build_query(query_fragment, gates, today),
                    "sort": "stars",
                    "order": "desc",
                    "per_page": gates["per_query"],
                },
            )
        except GitHubAPIError as error:
            if error.status_code in (401, 403, 429):
                raise
            if diagnostics is not None:
                diagnostics["query_errors"].append(
                    f"{query_fragment}: GitHub returned HTTP {error.status_code}"
                )
            continue
        except (RuntimeError, json.JSONDecodeError, UnicodeDecodeError) as error:
            if diagnostics is not None:
                diagnostics["query_errors"].append(f"{query_fragment}: {error}")
            continue

        if not isinstance(response, dict) or not isinstance(response.get("items"), list):
            if diagnostics is not None:
                diagnostics["query_errors"].append(f"{query_fragment}: malformed search response")
            continue
        if diagnostics is not None:
            diagnostics["search_results"] += len(response["items"])
        for repository in response.get("items", []):
            if (
                isinstance(repository, dict)
                and isinstance(repository.get("full_name"), str)
                and isinstance(repository.get("default_branch"), str)
                and isinstance(repository.get("pushed_at"), str)
                and type(repository.get("stargazers_count")) is int
            ):
                repositories.setdefault(repository["full_name"], repository)
        time.sleep(gates["search_pause_seconds"])

    if diagnostics is not None:
        diagnostics["unique_repositories"] = len(repositories)
    return sorted(
        repositories.values(),
        key=lambda repository: (-repository["stargazers_count"], repository["full_name"]),
    )


def _is_test_file(path):
    name = path.rsplit("/", 1)[-1].lower()
    return any(marker in name for marker in TEST_FILE_MARKERS) or name.endswith("_test.go")


def _is_readme(path):
    name = path.rsplit("/", 1)[-1].lower()
    return name.startswith("readme") and name.endswith(".md")


def _readme_priority(path):
    name = path.rsplit("/", 1)[-1].lower()
    if name.startswith("readme.en"):
        return 0
    if name == "readme.md":
        return 1
    return 2


def _is_code_file(path):
    name = path.rsplit("/", 1)[-1].lower()
    return (
        Path(path).suffix.lower() in CODE_EXTENSIONS
        and not _is_test_file(path)
        and name not in IGNORED_SOURCE_FILENAMES
    )


def _humanize_example_path(path):
    parts = path.split("/")
    name = parts[-1]
    if name.casefold() in {"c", "cpp", "cxx", "go", "java", "js", "py", "python", "rust", "ts", "zig"} and len(parts) > 1:
        name = parts[-2]
    if name.casefold() in {
        "chapter", "chapters", "demo", "demos", "example", "examples",
        "exercise", "exercises", "lesson", "lessons", "sample", "samples",
        "tutorial", "tutorials",
    } and len(parts) > 1:
        name = parts[-2]
    name = re.sub(r"^\d+[_-]*", "", name)
    return re.sub(r"[_-]+", " ", name).strip().title() or path


def _source_file_priority(path):
    name = path.rsplit("/", 1)[-1].lower()
    if "demo" in name or "example" in name:
        return 0
    if "exercise" in name:
        return 1
    if "solution" in name:
        return 2
    return 3


def extract_source_overview(source, extension):
    """Return a short author-written code comment/docstring, if present."""
    comments = []
    if extension == ".py":
        try:
            tree = ast.parse(source)
        except SyntaxError:
            tree = None
        if tree is not None:
            nodes = [
                node for node in ast.walk(tree)
                if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
            ]
            for node in nodes:
                docstring = ast.get_docstring(node)
                if docstring:
                    comments.append(docstring)
    if not comments:
        for line in source.splitlines():
            stripped = line.strip()
            if stripped.startswith(("///", "//", "#", "/*", "*")):
                comment = re.sub(r"^(///|//|#|/\*|\*)\s?", "", stripped)
                comments.append(re.sub(r"\s*\*/$", "", comment).strip())

    ignored_markers = (
        "copyright",
        "license",
        "you may not use this file",
        "all rights reserved",
        "entry point to",
        "creates source code for",
        "for more tutorials",
        "more tutorials:",
        "https://",
        "unless required by applicable law",
        "distributed on an as is basis",
    )
    for comment in comments:
        text = " ".join(comment.split())
        if (
            len(text) < 30
            or any(marker in text.casefold() for marker in ignored_markers)
            or any(
                char.isalpha()
                and not char.isascii()
                and "LATIN" not in unicodedata.name(char, "")
                for char in text
            )
        ):
            continue
        words = re.findall(r"[A-Za-z][A-Za-z0-9_]*", text)
        if len(words) < 7 or not re.search(
            r"\b(returns?|reads?|parses?|maps?|demonstrates?|creates?|handles?|uses?|"
            r"implements?|extracts?|processes?|loads?|saves?|stores?|provides?|converts?|"
            r"retrieves?|sends?|writes?|shows?|counts?|validates?|builds?|fetches?|scans?)\b",
            text,
            re.IGNORECASE,
        ):
            continue
        sentences = re.split(r"(?<=[.!?])\s+", text)
        summary = " ".join(sentences[:2]).strip()
        words = summary.split()
        return " ".join(words[:30]) + ("..." if len(words) > 30 else "")
    return None


def _read_repository_file(repository, branch, path):
    encoded_path = urllib.parse.quote(path, safe="/")
    response = github_api(
        f"/repos/{repository}/contents/{encoded_path}",
        {"ref": branch},
    )
    if not isinstance(response, dict) or response.get("encoding") != "base64":
        raise RuntimeError(f"GitHub returned an unsupported file response for {path}")
    try:
        encoded_content = "".join(response["content"].split())
        return base64.b64decode(encoded_content, validate=True).decode("utf-8")
    except (KeyError, ValueError, UnicodeDecodeError) as error:
        raise RuntimeError(f"GitHub returned invalid file content for {path}") from error


def add_source_overviews(picks):
    """Attach concise source-authored explanations to the chosen example folders."""
    for index, (level, pick, diagnostics) in enumerate(picks):
        if pick is None:
            continue
        candidates = [pick, *pick.get("alternates", [])]
        for candidate in candidates[:4]:
            repository = candidate["repository"]
            for unit in candidate["facts"]["example_units"]:
                for path in unit["code_files"][:3]:
                    try:
                        source = _read_repository_file(
                            repository["full_name"], repository["default_branch"], path
                        )
                    except GitHubAPIError as error:
                        if error.status_code == 404:
                            diagnostics["inspection_errors"].append(
                                f"{repository['full_name']}/{path}: source file not found"
                            )
                            continue
                        raise
                    overview = extract_source_overview(source, Path(path).suffix.lower())
                    if overview:
                        unit["source_overview"] = overview
                        unit["source_overview_file"] = path
                        break
            explained_units = [
                unit for unit in candidate["facts"]["example_units"]
                if unit.get("source_overview")
            ]
            diagnostics["without_source_overview"] += (
                len(candidate["facts"]["example_units"]) - len(explained_units)
            )
            if explained_units:
                candidate["facts"]["example_units"] = explained_units
                candidate.pop("alternates", None)
                picks[index] = (level, candidate, diagnostics)
                break
        else:
            picks[index] = (level, None, diagnostics)


def discover_example_units(tree_entries, gates, rejections=None):
    """Find small, documented code folders under configured example-like paths."""
    rejections = rejections if rejections is not None else {}
    files_by_directory = {}
    for entry in tree_entries:
        if not isinstance(entry, dict) or entry.get("type") != "blob" or not entry.get("path"):
            continue
        path = entry["path"]
        parent = path.rsplit("/", 1)[0] if "/" in path else ""
        files_by_directory.setdefault(parent, []).append(entry)

    example_markers = {name.casefold() for name in gates["example_directory_names"]}
    units = []
    for directory, entries in files_by_directory.items():
        path_parts = directory.split("/") if directory else []
        if (
            not path_parts
            or path_parts[-1].casefold() in IGNORED_EXAMPLE_DIRECTORY_NAMES
            or any(part.casefold() in {"__tests__", "test", "tests"} for part in path_parts)
        ):
            continue
        marker_indexes = [
            index for index, part in enumerate(path_parts)
            if part.casefold() in example_markers
        ]
        if not marker_indexes:
            continue

        code_files = sorted(entry["path"] for entry in entries if _is_code_file(entry["path"]))
        if not code_files:
            continue
        if any(
            entry["path"] in code_files
            and entry.get("size", 0) > gates["max_source_file_bytes"]
            for entry in entries
        ):
            rejections["source_file_too_large"] = (
                rejections.get("source_file_too_large", 0) + 1
            )
            continue
        if len(code_files) > gates["max_code_files_per_example"]:
            rejections["too_many_source_files"] = rejections.get("too_many_source_files", 0) + 1
            continue

        readme_candidates = [
            (0, item)
            for item in entries
            if _is_readme(item["path"])
        ]
        for ancestor_index in range(len(path_parts) - 1, marker_indexes[-1], -1):
            ancestor = "/".join(path_parts[:ancestor_index])
            readme_candidates.extend(
                (len(path_parts) - ancestor_index, item)
                for item in files_by_directory.get(ancestor, [])
                if _is_readme(item["path"])
            )
        readme = min(
            readme_candidates,
            key=lambda candidate: (
                _readme_priority(candidate[1]["path"]),
                candidate[0],
                candidate[1]["path"],
            ),
            default=(0, None),
        )[1]
        if readme is None:
            rejections["missing_readme"] = rejections.get("missing_readme", 0) + 1
        elif readme.get("size", 0) < gates["min_example_readme_bytes"]:
            rejections["readme_too_short"] = rejections.get("readme_too_short", 0) + 1
            readme = None

        direct_tests = sorted(
            entry["path"] for entry in entries
            if entry.get("type") == "blob" and _is_test_file(entry["path"])
        )
        source_files = sorted(
            code_files,
            key=lambda path: (_source_file_priority(path), path),
        )
        units.append({
            "path": directory,
            "title": _humanize_example_path(directory),
            "readme": readme["path"] if readme else None,
            "readme_is_english": bool(readme and _readme_priority(readme["path"]) == 0),
            "code_files": source_files,
            "test_files": direct_tests,
        })

    units.sort(key=lambda unit: (
        not unit["readme_is_english"],
        not bool(unit["test_files"]),
        len(unit["code_files"]),
        unit["path"],
    ))
    return units


def inspect_repository(repository, gates):
    branch = urllib.parse.quote(repository["default_branch"], safe="")
    tree = github_api(
        f"/repos/{repository['full_name']}/git/trees/{branch}",
        {"recursive": "1"},
    )
    if not isinstance(tree, dict) or not isinstance(tree.get("tree"), list):
        raise RuntimeError("GitHub returned a malformed repository tree")
    if tree.get("truncated"):
        return {"example_units": [], "tree_truncated": True, "has_tests": False}

    entries = tree["tree"]
    example_rejections = {}
    units = discover_example_units(entries, gates, example_rejections)
    tests_found = any(
        entry.get("type") == "blob" and _is_test_file(entry.get("path", ""))
        for entry in entries
    )
    return {
        "example_units": units,
        "example_rejections": example_rejections,
        "tree_truncated": False,
        "has_tests": tests_found,
    }


def passes_quality_gates(repository, facts, gates):
    return bool(
        (not gates["require_license"] or repository.get("license"))
        and not facts["tree_truncated"]
        and facts["example_units"]
    )


def score_repository(repository, facts, star_delta, gates, today):
    pushed_date = date.fromisoformat(repository["pushed_at"][:10])
    days_since_push = max(0, (today - pushed_date).days)
    score = (
        math.log10(max(repository["stargazers_count"], 1))
        + 0.5 * math.log10(1 + max(star_delta, 0))
        + max(0, 1 - days_since_push / gates["max_age_days"])
    )
    unit = facts["example_units"][0]
    score += 0.4 if unit["readme_is_english"] else 0
    score += 0.3 if unit["test_files"] else 0
    score -= min(len(unit["code_files"]), 12) * 0.05
    return round(score, 3)


def _new_diagnostics():
    return {
        "search_results": 0,
        "unique_repositories": 0,
        "inspected": 0,
        "without_license": 0,
        "without_documented_examples": 0,
        "without_source_overview": 0,
        "without_level_relevance": 0,
        "example_folders_missing_readme": 0,
        "example_folders_with_short_readme": 0,
        "example_folders_with_too_many_files": 0,
        "example_folders_with_large_source_files": 0,
        "already_selected_examples": 0,
        "run_limit_reached": 0,
        "not_recently_pushed": 0,
        "query_errors": [],
        "inspection_errors": [],
    }


def pick_for_level(level, gates, state, today, diagnostics=None):
    diagnostics = diagnostics if diagnostics is not None else _new_diagnostics()
    candidates = discover(level, gates, today, diagnostics)
    fresh_candidates = []

    for repository in candidates:
        if not repository.get("license") and gates["require_license"]:
            diagnostics["without_license"] += 1
            continue
        if not repository.get("pushed_at"):
            diagnostics["not_recently_pushed"] += 1
            continue
        if diagnostics["inspected"] >= gates["inspect_limit_per_level"]:
            break

        name = repository["full_name"]
        current_stars = repository.get("stargazers_count", 0)
        previous_stars = state["last_seen_stars"].get(name, current_stars)
        star_delta = max(0, current_stars - previous_stars)
        diagnostics["inspected"] += 1

        try:
            facts = inspect_repository(repository, gates)
        except GitHubAPIError as error:
            if error.status_code == 404:
                diagnostics["inspection_errors"].append(f"{name}: repository or branch not found")
                continue
            if error.status_code in (401, 403, 429):
                raise
            diagnostics["inspection_errors"].append(
                f"{name}: GitHub returned HTTP {error.status_code}"
            )
            continue
        except (RuntimeError, json.JSONDecodeError, UnicodeDecodeError) as error:
            diagnostics["inspection_errors"].append(f"{name}: {error}")
            continue
        state["last_seen_stars"][name] = current_stars

        if facts["tree_truncated"]:
            diagnostics["inspection_errors"].append(
                f"{name}: GitHub truncated the repository tree; skipped for safety"
            )
            continue
        example_rejections = facts.get("example_rejections", {})
        diagnostics["example_folders_missing_readme"] += example_rejections.get(
            "missing_readme", 0
        )
        diagnostics["example_folders_with_short_readme"] += example_rejections.get(
            "readme_too_short", 0
        )
        diagnostics["example_folders_with_too_many_files"] += example_rejections.get(
            "too_many_source_files", 0
        )
        diagnostics["example_folders_with_large_source_files"] += example_rejections.get(
            "source_file_too_large", 0
        )
        if not facts["example_units"]:
            diagnostics["without_documented_examples"] += 1
            continue
        relevant_units = []
        for unit in facts["example_units"]:
            relevance = score_concept_relevance(unit, level)
            if relevance:
                unit["concept_relevance"] = relevance
                relevant_units.append(unit)
        if not relevant_units:
            diagnostics["without_level_relevance"] += 1
            continue
        relevant_units.sort(key=lambda unit: (
            -unit["concept_relevance"],
            not unit["readme_is_english"],
            not bool(unit["test_files"]),
            len(unit["code_files"]),
            unit["path"],
        ))
        facts["example_units"] = relevant_units

        selected_prefix = f"{name}:"
        fresh_units = [
            unit for unit in facts["example_units"]
            if f"{selected_prefix}{unit['path']}" not in state["selected_examples"]
        ]
        if not fresh_units:
            diagnostics["already_selected_examples"] += 1
            continue
        facts["example_units"] = fresh_units[:gates["max_examples_per_repository"]]

        if not passes_quality_gates(repository, facts, gates):
            continue
        candidate = {
            "repository": repository,
            "facts": facts,
            "star_delta": star_delta,
            "score": score_repository(repository, facts, star_delta, gates, today),
        }
        fresh_candidates.append(candidate)

    fresh_candidates.sort(key=_candidate_order)
    selected = fresh_candidates[0] if fresh_candidates else None
    if selected:
        selected["alternates"] = fresh_candidates[1:4]
    return selected


def _candidate_order(candidate):
    return (
        -candidate["facts"]["example_units"][0]["concept_relevance"],
        -candidate["score"],
        candidate["repository"]["full_name"],
    )


def _markdown_text(value):
    text = " ".join(str(value or "").split())
    return re.sub(r"([\\`*_{}\[\]()#+.!|>])", r"\\\1", text)


def _markdown_code(value):
    return f"`{str(value).replace('`', '')}`"


def score_concept_relevance(unit, level):
    searchable = unit["path"]
    searchable = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", searchable)
    searchable = re.sub(r"[^A-Za-z0-9]+", " ", searchable).casefold()
    excluded_terms = level.get("excluded_path_keywords", [])
    for term in excluded_terms:
        normalized_term = re.sub(r"[^A-Za-z0-9]+", " ", term).strip().casefold()
        if normalized_term and re.search(
            r"(?<![a-z0-9])" + re.escape(normalized_term).replace(r"\ ", r"\s+") + r"(?![a-z0-9])",
            searchable,
        ):
            unit["matched_languages"] = []
            unit["matched_concepts"] = []
            return 0
    matched_terms = set()
    for term in level["concept_keywords"]:
        normalized_term = re.sub(r"[^A-Za-z0-9]+", " ", term).strip().casefold()
        if not normalized_term:
            continue
        pattern = r"(?<![a-z0-9])" + re.escape(normalized_term).replace(r"\ ", r"\s+") + r"(?![a-z0-9])"
        if re.search(pattern, searchable):
            matched_terms.add(term)
    extensions = {Path(path).suffix.lower() for path in unit["code_files"]}
    unit["matched_languages"] = sorted(
        language for language in level["source_languages"]
        if extensions & LANGUAGE_EXTENSIONS[language]
    )
    unit["matched_concepts"] = sorted(matched_terms)
    return len(matched_terms) if unit["matched_languages"] else 0


def _github_file_url(repository, path, branch):
    encoded_path = urllib.parse.quote(path, safe="/")
    encoded_branch = urllib.parse.quote(branch, safe="")
    return f"https://github.com/{repository}/blob/{encoded_branch}/{encoded_path}"


def _github_folder_url(repository, path, branch):
    encoded_path = urllib.parse.quote(path, safe="/")
    encoded_branch = urllib.parse.quote(branch, safe="")
    return f"https://github.com/{repository}/tree/{encoded_branch}/{encoded_path}"


def _format_diagnostics(diagnostics):
    parts = [
        f"{diagnostics['unique_repositories']} unique repositories from "
        f"{diagnostics['search_results']} search results",
        f"{diagnostics['inspected']} repository trees inspected",
    ]
    rejected = []
    for key, label in (
        ("without_license", "no license"),
        ("without_documented_examples", "no eligible small example folder"),
        ("without_level_relevance", "no folder matching this level's concept keywords"),
        ("without_source_overview", "no source-authored overview available"),
        ("already_selected_examples", "example folders already reported"),
        ("run_limit_reached", f"run limit of {MAX_EXAMPLES_PER_RUN} new example folders reached"),
        ("not_recently_pushed", "missing push date"),
    ):
        if diagnostics[key]:
            rejected.append(f"{diagnostics[key]} {label}")
    folder_rejections = []
    for key, label in (
        ("example_folders_missing_readme", "folders without a README (tracker guide used)"),
        ("example_folders_with_short_readme", "example folders with a short README"),
        ("example_folders_with_too_many_files", "example folders over the source-file limit"),
        ("example_folders_with_large_source_files", "folders with an oversized source file"),
    ):
        if diagnostics[key]:
            folder_rejections.append(f"{diagnostics[key]} {label}")
    if rejected:
        parts.append("rejected: " + ", ".join(rejected))
    if folder_rejections:
        parts.append("folder checks: " + ", ".join(folder_rejections))
    if diagnostics["query_errors"]:
        parts.append(f"{len(diagnostics['query_errors'])} search query error(s)")
    if diagnostics["inspection_errors"]:
        parts.append(f"{len(diagnostics['inspection_errors'])} inspection error(s)")
    return "; ".join(parts) + "."


def render_report(generated_at, picks):
    selected_count = sum(
        len(pick["facts"]["example_units"])
        for _, pick, _ in picks
        if pick is not None
    )
    lines = [
        f"# Small code examples — {generated_at}",
        "",
        f"**Fresh example folders:** {selected_count} "
        f"(target {MIN_EXAMPLES_PER_RUN}, maximum {MAX_EXAMPLES_PER_RUN} per run).",
        "",
        "Each result is a small code folder with a tracker-generated learning overview. "
        "Repository documentation and tests are linked when available.",
        "",
    ]
    if selected_count < MIN_EXAMPLES_PER_RUN:
        lines.extend([
            f"> WARNING: Only {selected_count} fresh qualifying example folder(s) were found. "
            "Previously selected folders are not reused to reach the target.",
            "",
        ])

    for level, pick, level_diagnostics in picks:
        lines.extend([f"## {level['name']}", "", f"**Learning goal:** {level['goal']}", ""])
        if pick is None:
            if level_diagnostics.get("run_limit_reached"):
                lines.extend([
                    "_Fresh candidates were found, but the per-run limit was reached._",
                    "",
                    f"Search result: {_format_diagnostics(level_diagnostics)}",
                    "",
                ])
            else:
                lines.extend([
                    "_No eligible small concept example found._",
                    "",
                    f"Search result: {_format_diagnostics(level_diagnostics)}",
                    "",
                ])
            for error in level_diagnostics["query_errors"][:3]:
                lines.extend([f"- Query issue: {_markdown_text(error)}"])
            for error in level_diagnostics["inspection_errors"][:3]:
                lines.extend([f"- Inspection issue: {_markdown_text(error)}"])
            lines.append("")
            continue

        repository = pick["repository"]
        facts = pick["facts"]
        name = repository["full_name"]
        branch = repository["default_branch"]
        description = _markdown_text(repository.get("description") or "No description provided.")
        lines.extend([
            f"**Repository:** [{_markdown_text(name)}]({repository['html_url']}) "
            f"({repository['stargazers_count']} stars; "
            f"{_markdown_text(repository.get('language') or 'language not specified')})",
            f"**Project summary:** {description}",
            f"**Why selected:** score {pick['score']}; observed star change "
            f"+{pick['star_delta']} since the previous scan.",
            "",
            "**Small concepts to study:**",
        ])
        for unit in facts["example_units"]:
            folder_url = _github_folder_url(name, unit["path"], branch)
            lines.append(
                f"- **{_markdown_text(unit['title'])}** — "
                f"[open {_markdown_code(unit['path'])}]({folder_url})."
            )
            if unit.get("readme"):
                readme_url = _github_file_url(name, unit["readme"], branch)
                lines.append(
                    f"  - [Read {'English notes' if unit['readme_is_english'] else 'project README'}]"
                    f"({readme_url})."
                )
            matched_concepts = unit.get("matched_concepts", [])
            primary_concept = next(
                (term for term in level["concept_keywords"] if term in matched_concepts),
                None,
            )
            guide = level.get("concept_guides", {}).get(primary_concept, {})
            useful_for = guide.get("useful_for") or "studying this topic in a small code sample"
            lines.extend([
                f"  - **Exact concept:** {_markdown_text(primary_concept or unit['title'])} "
                f"in {', '.join(unit['matched_languages'])}; "
                f"{len(unit['code_files'])} implementation file(s).",
                f"  - **Overview:** {_markdown_text(guide.get('what') or 'The folder name and linked source identify this learning topic.')} "
                f"Useful for {_markdown_text(useful_for.rstrip('. '))}."
            ])
            if unit.get("source_overview"):
                overview_path = unit["source_overview_file"]
                overview_url = _github_file_url(name, overview_path, branch)
                lines.append(
                    f"  - **What this code does:** {_markdown_text(unit['source_overview'])} "
                    f"[Source]({overview_url})."
                )
            if unit.get("matched_concepts"):
                lines.append(
                    "  - **Folder evidence:** "
                    + _markdown_code(unit["path"])
                    + " matches "
                    + ", ".join(_markdown_text(term) for term in unit["matched_concepts"])
                    + "."
                )
            code_links = [
                f"[{_markdown_code(path.rsplit('/', 1)[-1])}]"
                f"({_github_file_url(name, path, branch)})"
                for path in unit["code_files"][:3]
            ]
            if code_links:
                lines.append(f"  - **Read/try:** {' · '.join(code_links)}.")
                source_names = " ".join(
                    path.rsplit("/", 1)[-1].lower() for path in unit["code_files"]
                )
                study_steps = []
                if "demo" in source_names or "example" in source_names:
                    study_steps.append("read the demo/example")
                if "exercise" in source_names:
                    study_steps.append("try the exercise")
                if "solution" in source_names:
                    study_steps.append("compare with the solution")
                if study_steps:
                    lines.append(f"  - **Suggested order:** {' → '.join(study_steps)}.")
            if unit["test_files"]:
                test_links = [
                    f"[{_markdown_code(path.rsplit('/', 1)[-1])}]"
                    f"({_github_file_url(name, path, branch)})"
                    for path in unit["test_files"][:2]
                ]
                lines.append(f"  - **Check behavior:** {' · '.join(test_links)}.")
            else:
                lines.append("  - **Check behavior:** No test file was found in this folder.")
            if not unit["readme_is_english"]:
                if unit.get("readme"):
                    lines.append(
                        "  - README language is not verified; the source overview is "
                        "author-written and is not translated."
                    )
                else:
                    lines.append(
                        "  - No README was found; the implementation overview comes from "
                        "author-written source documentation. Run instructions were not verified."
                    )
        lines.extend([
            "",
            f"**Search result:** {_format_diagnostics(level_diagnostics)}",
            "",
        ])
        for error in level_diagnostics["inspection_errors"][:3]:
            lines.append(f"- Inspection issue: {_markdown_text(error)}")
        for error in level_diagnostics["query_errors"][:3]:
            lines.append(f"- Query issue: {_markdown_text(error)}")
        if level_diagnostics["inspection_errors"] or level_diagnostics["query_errors"]:
            lines.append("")

    return "\n".join(lines) + "\n"


def build_report_payload(generated_at, picks):
    """Build the stable JSON handoff consumed by other project components."""
    levels = []
    for level, pick, diagnostics in picks:
        selection = None
        if pick is not None:
            repository = pick["repository"]
            facts = pick["facts"]
            branch = repository["default_branch"]
            repository_name = repository["full_name"]
            examples = []
            for unit in facts["example_units"]:
                source_overview_file = unit.get("source_overview_file")
                examples.append({
                    "title": unit["title"],
                    "path": unit["path"],
                    "url": _github_folder_url(repository_name, unit["path"], branch),
                    "readme_path": unit.get("readme"),
                    "readme_url": (
                        _github_file_url(repository_name, unit["readme"], branch)
                        if unit.get("readme") else None
                    ),
                    "code_files": [
                        {
                            "path": path,
                            "url": _github_file_url(repository_name, path, branch),
                        }
                        for path in unit["code_files"]
                    ],
                    "test_files": [
                        {
                            "path": path,
                            "url": _github_file_url(repository_name, path, branch),
                        }
                        for path in unit["test_files"]
                    ],
                    "matched_concepts": unit.get("matched_concepts", []),
                    "matched_languages": unit.get("matched_languages", []),
                    "source_overview": unit.get("source_overview"),
                    "source_overview_file": source_overview_file,
                    "source_overview_url": (
                        _github_file_url(repository_name, source_overview_file, branch)
                        if source_overview_file else None
                    ),
                })
            selection = {
                "repository": {
                    "full_name": repository_name,
                    "url": repository["html_url"],
                    "default_branch": branch,
                    "description": repository.get("description"),
                    "language": repository.get("language"),
                    "stargazers_count": repository.get("stargazers_count"),
                    "license": repository.get("license"),
                },
                "score": pick.get("score"),
                "star_delta": pick.get("star_delta"),
                "examples": examples,
            }
        if selection:
            status = "selected"
        elif diagnostics.get("run_limit_reached"):
            status = "run_limit_reached"
        else:
            status = "not_found"
        levels.append({
            "name": level["name"],
            "goal": level["goal"],
            "status": status,
            "selection": selection,
            "diagnostics": diagnostics,
        })
    return {
        "schema_version": 1,
        "generated_at": generated_at,
        "source": "repo-finder",
        "learning_levels": levels,
    }


def build_implementation_queue(previous_report, current_report, today):
    queue = []
    seen = set()

    def candidates_from(report):
        if not isinstance(report, dict):
            return
        queued = report.get("implementation_queue")
        if isinstance(queued, list):
            for item in queued:
                if isinstance(item, dict):
                    yield item
            return
        for level in report.get("learning_levels", []):
            if not isinstance(level, dict) or level.get("status") != "selected":
                continue
            selection = level.get("selection")
            if not isinstance(selection, dict):
                continue
            repository = selection.get("repository")
            if not isinstance(repository, dict):
                continue
            for example in selection.get("examples", []):
                yield {
                    "learning_level": {"name": level.get("name"), "goal": level.get("goal")},
                    "repository": repository,
                    "example": example,
                }

    for report in (previous_report, current_report):
        if not isinstance(report, dict) or not str(report.get("generated_at", "")).startswith(
            today.isoformat()
        ):
            continue
        for item in candidates_from(report):
            repository = item.get("repository")
            example = item.get("example")
            level = item.get("learning_level")
            if not all(isinstance(value, dict) for value in (repository, example, level)):
                continue
            full_name = repository.get("full_name")
            path = example.get("path")
            if not isinstance(full_name, str) or not isinstance(path, str):
                continue
            identity = f"{full_name.casefold()}:{path}"
            if identity in seen:
                continue
            seen.add(identity)
            queue.append(item)
    return queue


def update_report_index(index_path, generated_at, picks):
    selected_names = ", ".join(
        pick["repository"]["full_name"] for _, pick, _ in picks if pick
    ) or "none"
    timestamp = datetime.strptime(
        generated_at, "%Y-%m-%dT%H:%M:%S.%fZ"
    ).strftime("%Y%m%dT%H%M%S%fZ")
    report_filename = f"{timestamp}.md"
    entry_prefix = f"- [{generated_at}]"
    lines = (
        [line for line in index_path.read_text(encoding="utf-8").splitlines()
         if not line.startswith(entry_prefix)]
        if index_path.exists()
        else ["# Report index", ""]
    )
    lines.append(f"- [{generated_at}]({report_filename}): {selected_names}")
    _write_text_atomically(index_path, "\n".join(lines) + "\n")


def _write_text_atomically(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, delete=False
        ) as temporary:
            temporary.write(content)
            temporary_path = Path(temporary.name)
        temporary_path.replace(path)
    finally:
        if temporary_path and temporary_path.exists():
            temporary_path.unlink()


def load_state(path=STATE_PATH):
    if not path.exists():
        return {"last_seen_stars": {}, "selected_examples": {}}
    state = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(state, dict):
        raise ValueError(f"{path} must contain a JSON object")
    if not isinstance(state.get("last_seen_stars"), dict) or not isinstance(
        state.get("selected_examples", {}), dict
    ):
        raise ValueError(f"{path} must contain last_seen_stars and selected_examples objects")
    # Previous versions deduplicated entire repositories; the new tracker deduplicates
    # the individual example folders, so old whole-repository selections do not apply.
    return {
        "last_seen_stars": state["last_seen_stars"],
        "selected_examples": state.get("selected_examples", {}),
    }


def validate_quality_gates(gates):
    if not isinstance(gates, dict):
        raise ValueError("Quality-gate configuration must be a JSON object")
    positive_integer_keys = (
        "max_age_days",
        "per_query",
        "inspect_limit_per_level",
        "min_example_readme_bytes",
        "max_code_files_per_example",
        "max_source_file_bytes",
        "max_examples_per_repository",
    )
    for key in positive_integer_keys:
        if type(gates.get(key)) is not int or gates[key] <= 0:
            raise ValueError(f"Configuration value {key!r} must be a positive integer")
    if type(gates.get("min_stars")) is not int or gates["min_stars"] < 0:
        raise ValueError("Configuration value 'min_stars' must be a non-negative integer")
    if gates["per_query"] > 100:
        raise ValueError("Configuration value 'per_query' must not exceed GitHub's 100-result limit")
    if (type(gates.get("search_pause_seconds")) not in (int, float)
            or gates["search_pause_seconds"] < 0):
        raise ValueError("Configuration value 'search_pause_seconds' must be non-negative")
    if not isinstance(gates.get("require_license"), bool):
        raise ValueError("Configuration value 'require_license' must be a boolean")
    markers = gates.get("example_directory_names")
    if not isinstance(markers, list) or not markers or not all(
        isinstance(marker, str) and marker.strip() for marker in markers
    ):
        raise ValueError("Configuration must define example directory names")


def validate_learning_levels(levels_config):
    if not isinstance(levels_config, dict):
        raise ValueError("Learning-level configuration must be a JSON object")
    levels = levels_config.get("learning_levels")
    if not isinstance(levels, list) or not levels:
        raise ValueError("Configuration must define at least one learning level")
    names = set()
    for level in levels:
        if not isinstance(level, dict):
            raise ValueError("Every learning level must be an object")
        for field in ("name", "goal"):
            if not isinstance(level.get(field), str) or not level[field].strip():
                raise ValueError(f"Every learning level must have a non-empty {field}")
        if level["name"] in names:
            raise ValueError(f"Learning level names must be unique: {level['name']}")
        if not isinstance(level.get("queries"), list) or not level["queries"] or not all(
            isinstance(query, str) and query.strip() for query in level["queries"]
        ):
            raise ValueError(f"Learning level {level['name']!r} must define search queries")
        if not isinstance(level.get("concept_keywords"), list) or not all(
            isinstance(term, str) and term.strip() for term in level["concept_keywords"]
        ):
            raise ValueError(f"Learning level {level['name']!r} must define concept keywords")
        excluded_terms = level.get("excluded_path_keywords", [])
        if not isinstance(excluded_terms, list) or not all(
            isinstance(term, str) and term.strip() for term in excluded_terms
        ):
            raise ValueError(
                f"Learning level {level['name']!r} has invalid excluded path keywords"
            )
        guides = level.get("concept_guides")
        if not isinstance(guides, dict) or any(
            not isinstance(guides.get(term), dict)
            or any(
                not isinstance(guides[term].get(field), str)
                or not guides[term][field].strip()
                for field in ("what", "useful_for")
            )
            for term in level["concept_keywords"]
        ):
            raise ValueError(
                f"Learning level {level['name']!r} must define what/usefulness guides "
                "for every concept keyword"
            )
        if not isinstance(level.get("source_languages"), list) or not all(
            language in LANGUAGE_EXTENSIONS for language in level["source_languages"]
        ):
            raise ValueError(f"Learning level {level['name']!r} has unsupported source languages")
        names.add(level["name"])


def run_tracker(levels_config, gates, state, today):
    picks = []
    remaining = MAX_EXAMPLES_PER_RUN
    for level in levels_config["learning_levels"]:
        diagnostics = _new_diagnostics()
        if remaining:
            pick = pick_for_level(level, gates, state, today, diagnostics)
        else:
            diagnostics["run_limit_reached"] = 1
            pick = None
        if pick:
            units = pick["facts"]["example_units"][:remaining]
            pick["facts"]["example_units"] = units
            remaining -= len(units)
            if remaining == 0:
                diagnostics["run_limit_reached"] = 1
        picks.append((level, pick, diagnostics))
        if pick:
            name = pick["repository"]["full_name"]
            for unit in pick["facts"]["example_units"]:
                state["selected_examples"][f"{name}:{unit['path']}"] = today.isoformat()
    return picks


def retain_explained_picks(picks, state, previously_selected, today):
    state["selected_examples"] = dict(previously_selected)
    for index, (level, pick, diagnostics) in enumerate(picks):
        if pick is None:
            continue
        units = pick["facts"]["example_units"]
        explained_units = [unit for unit in units if unit.get("source_overview")]
        diagnostics["without_source_overview"] += len(units) - len(explained_units)
        if not explained_units:
            picks[index] = (level, None, diagnostics)
            continue
        pick["facts"]["example_units"] = explained_units
        repository_name = pick["repository"]["full_name"]
        for unit in explained_units:
            state["selected_examples"][f"{repository_name}:{unit['path']}"] = today.isoformat()
    return picks


def main():
    levels_config = json.loads(LEVELS_PATH.read_text(encoding="utf-8"))
    gates = json.loads(QUALITY_GATES_PATH.read_text(encoding="utf-8"))
    validate_learning_levels(levels_config)
    validate_quality_gates(gates)
    state = load_state()
    previously_selected = dict(state["selected_examples"])
    now = datetime.now(timezone.utc)
    generated_at = now.strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    today = now.date()
    picks = run_tracker(levels_config, gates, state, today)
    add_source_overviews(picks)
    picks = retain_explained_picks(picks, state, previously_selected, today)
    report = render_report(generated_at, picks)
    report_stem = now.strftime("%Y%m%dT%H%M%S%fZ")
    report_path = REPORTS_DIR / f"{report_stem}.md"
    payload = build_report_payload(generated_at, picks)
    _write_text_atomically(report_path, report)
    latest_path = REPORTS_DIR / "latest.json"
    previous_report = None
    if latest_path.exists():
        try:
            previous_report = json.loads(latest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            raise RuntimeError(f"Unable to read previous finder report: {error}") from error
    payload["implementation_queue"] = build_implementation_queue(
        previous_report, payload, today
    )
    machine_report = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    _write_text_atomically(REPORTS_DIR / f"{report_stem}.json", machine_report)
    _write_text_atomically(latest_path, machine_report)
    _write_text_atomically(STATE_PATH, json.dumps(state, indent=2, sort_keys=True) + "\n")
    update_report_index(REPORTS_DIR / "INDEX.md", generated_at, picks)
    print(report, end="")


if __name__ == "__main__":
    main()
