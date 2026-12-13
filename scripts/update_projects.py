"""Rewrite the "Latest projects" block of README.md from the GitHub API.

Runs daily in GitHub Actions. Only the text between the two marker comments
is replaced, so the rest of the profile stays hand-written.
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.request
from pathlib import Path

USER = os.environ.get("PROFILE_USER", "ademmrewind")
README = Path(__file__).resolve().parent.parent / "README.md"
START, END = "<!-- latest-projects:start -->", "<!-- latest-projects:end -->"
SKIP = {USER.lower(), f"{USER.lower()}.github.io"}
LIMIT = 6


def fetch_repos() -> list[dict]:
    request = urllib.request.Request(
        f"https://api.github.com/users/{USER}/repos?per_page=100&sort=pushed",
        headers={"Accept": "application/vnd.github+json", "User-Agent": "profile-readme-updater"},
    )
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def render(repos: list[dict]) -> str:
    rows = ["| Project | What it is | Language |", "| --- | --- | --- |"]
    picked = [
        r for r in repos
        if not r.get("fork") and not r.get("archived") and r["name"].lower() not in SKIP and r.get("description")
    ][:LIMIT]
    for r in picked:
        name = f"[**{r['name']}**]({r['html_url']})"
        if r.get("homepage"):
            name += f" · [live]({r['homepage']})"
        description = r["description"].replace("|", "\\|")
        rows.append(f"| {name} | {description} | {r.get('language') or '—'} |")
    return "\n".join(rows)


def main() -> int:
    text = README.read_text(encoding="utf-8")
    pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)
    if not pattern.search(text):
        print("markers not found in README.md", file=sys.stderr)
        return 1
    updated = pattern.sub(f"{START}\n{render(fetch_repos())}\n{END}", text)
    if updated != text:
        README.write_text(updated, encoding="utf-8")
        print("README.md updated")
    else:
        print("README.md already up to date")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
