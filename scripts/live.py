"""Figures on the site that change over time, fetched once per build.

- Deployments, countries and globe points: the public map at deployments.absmach.eu.
- GitHub stars: the GitHub API (GITHUB_TOKEN is used when set, to avoid rate limits).
- Years in the open: counted from the first commit, July 2015.

Every fetch falls back to the committed snapshot (data/globe.json, FALLBACK_STARS),
so a build never fails because a service is down. Set MG_OFFLINE=1 to skip the
network entirely, for example when working without a connection.
"""

from __future__ import annotations

import datetime
import functools
import json
import os
import sys
import urllib.request
from pathlib import Path

import globe_data

ROOT = Path(__file__).resolve().parent.parent
REPO_API = "https://api.github.com/repos/absmach/magistrala"
FALLBACK_STARS = 2600
FIRST_COMMIT = datetime.date(2015, 7, 1)
WORDS = ["Zero", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten", "Eleven",
         "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen", "Seventeen", "Eighteen", "Nineteen", "Twenty"]


def _offline() -> bool:
    return os.environ.get("MG_OFFLINE", "") not in ("", "0", "false")


def _note(msg: str) -> None:
    print(f"live: {msg}", file=sys.stderr)


@functools.cache
def globe() -> dict:
    """The globe snapshot, with live deployment figures when the map can be reached."""
    data = json.loads((ROOT / "data" / "globe.json").read_text(encoding="utf-8"))
    if _offline():
        _note(f"offline, using snapshot: {data['total']} deployments")
        return data
    try:
        fresh = globe_data.deployments()
        if fresh["total"] <= 0:
            raise ValueError("no deployments parsed")
        data.update(fresh)
        _note(f"{data['total']} deployments in {len(data['countries'])} countries (live)")
    except Exception as exc:  # noqa: BLE001 - any failure keeps the snapshot
        _note(f"deployments map unavailable ({exc}); using snapshot: {data['total']}")
    return data


@functools.cache
def stars() -> str:
    """GitHub stars, rounded down to one decimal in thousands (2663 -> 2.6k)."""
    count = FALLBACK_STARS
    if not _offline():
        headers = {"User-Agent": "magistrala-website-build", "Accept": "application/vnd.github+json"}
        if os.environ.get("GITHUB_TOKEN"):
            headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
        try:
            req = urllib.request.Request(REPO_API, headers=headers)
            count = int(json.load(urllib.request.urlopen(req, timeout=15))["stargazers_count"])
            _note(f"{count} GitHub stars (live)")
        except Exception as exc:  # noqa: BLE001
            _note(f"GitHub API unavailable ({exc}); using {count}")
    if count < 1000:
        return str(count)
    return f"{int(count / 100) / 10:g}k"


def years() -> int:
    today = datetime.date.today()
    return today.year - FIRST_COMMIT.year - ((today.month, today.day) < (FIRST_COMMIT.month, FIRST_COMMIT.day))


def years_word() -> str:
    n = years()
    return WORDS[n] if n < len(WORDS) else str(n)
