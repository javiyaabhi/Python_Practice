"""Update the auto-generated section of README.md with repo stats and file index."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

START_MARKER = "<!-- AUTO-UPDATE:START -->"
END_MARKER = "<!-- AUTO-UPDATE:END -->"
IGNORED_DIRS = {".git", ".github", "__pycache__", ".venv", "venv", "node_modules"}


def fetch_repo_stats(repo: str, token: str | None) -> dict[str, int | str]:
    """Fetch stars and forks from the GitHub API, returning N/A on failure."""
    if not repo:
        return {"stars": "N/A", "forks": "N/A"}

    url = f"https://api.github.com/repos/{repo}"
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "readme-updater"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return {
                "stars": data.get("stargazers_count", 0),
                "forks": data.get("forks_count", 0),
            }
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        return {"stars": "N/A", "forks": "N/A"}


def collect_python_files(root: Path) -> list[Path]:
    """Return sorted relative paths of all .py files in the repository."""
    py_files: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in IGNORED_DIRS and not d.startswith("."))
        for name in sorted(filenames):
            if name.endswith(".py"):
                full_path = Path(dirpath) / name
                py_files.append(full_path.relative_to(root))
    return sorted(py_files)


def build_auto_section(root: Path) -> str:
    """Build the Markdown content to place between AUTO-UPDATE markers."""
    repo = os.environ.get("GITHUB_REPOSITORY", "javiyaabhi/Python_Practice")
    token = os.environ.get("GITHUB_TOKEN")
    event_name = os.environ.get("GITHUB_EVENT_NAME", "manual")
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    stats = fetch_repo_stats(repo, token)
    py_files = collect_python_files(root)

    lines = [
        START_MARKER,
        "",
        "### Repository Status",
        "",
        "| Metric | Value |",
        "| :--- | :--- |",
        f"| Python Files | {len(py_files)} |",
        f"| Stars | {stats['stars']} |",
        f"| Forks | {stats['forks']} |",
        f"| Last Updated | {now_utc} (via `{event_name}`) |",
        "",
        "### Practice Files",
        "",
    ]

    if py_files:
        for rel_path in py_files:
            posix_path = rel_path.as_posix()
            lines.append(f"- [{posix_path}](./{posix_path})")
    else:
        lines.append("_No Python practice files added yet. Add `.py` files and push to see them listed here automatically._")

    lines.extend(["", END_MARKER])
    return "\n".join(lines)


def main() -> None:
    root = Path(__file__).resolve().parents[2]
    readme_path = root / "README.md"
    if not readme_path.exists():
        raise FileNotFoundError(f"README.md not found at {readme_path}")

    content = readme_path.read_text(encoding="utf-8")
    if START_MARKER not in content or END_MARKER not in content:
        raise ValueError("README.md is missing AUTO-UPDATE markers")

    before = content.split(START_MARKER, 1)[0]
    after = content.split(END_MARKER, 1)[1]
    updated = before + build_auto_section(root) + after
    readme_path.write_text(updated, encoding="utf-8")


if __name__ == "__main__":
    main()
