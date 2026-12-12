#!/usr/bin/env python3
"""Check the built site in dist/: every internal link, image and anchor must resolve.

Run after `npm run build`. Exits non-zero on any broken reference.
"""

from __future__ import annotations

import sys
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

DIST = Path(__file__).resolve().parent.parent / "dist"


class Collector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.refs: list[tuple[str, str]] = []
        self.ids: set[str] = set()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.add(a["id"])
        for key in ("href", "src", "data-zoom"):
            if a.get(key):
                self.refs.append((tag, a[key]))


def target_file(path: str) -> Path | None:
    p = DIST / unquote(path).lstrip("/")
    if p.is_file():
        return p
    if (p / "index.html").is_file():
        return p / "index.html"
    return None


def main() -> int:
    pages: dict[Path, Collector] = {}
    for f in DIST.rglob("*.html"):
        c = Collector()
        c.feed(f.read_text(encoding="utf-8"))
        pages[f] = c

    broken: dict[str, list[str]] = defaultdict(list)
    checked = 0
    for f, c in pages.items():
        here = "/" + f.relative_to(DIST).as_posix()
        for tag, ref in c.refs:
            if tag == "use" or ref.startswith(("http://", "https://", "mailto:", "data:", "javascript:")):
                continue
            parts = urlsplit(ref)
            path = parts.path
            if not path:
                target = f
            else:
                if not path.startswith("/"):
                    path = str(Path(here).parent / path)
                if path.endswith("/") is False and "." not in path.rsplit("/", 1)[-1] and not target_file(path):
                    broken[here].append(f"{ref} (no page)")
                    continue
                target = target_file(path)
                if target is None:
                    broken[here].append(f"{ref} (missing)")
                    continue
            checked += 1
            frag = unquote(parts.fragment)
            if frag and target.suffix == ".html" and target in pages and frag not in pages[target].ids:
                broken[here].append(f"{ref} (no #{frag})")

    total = sum(len(v) for v in broken.values())
    for page, items in sorted(broken.items()):
        print(page)
        for item in sorted(set(items)):
            print("   ", item)
    print(f"\nchecked {checked} references in {len(pages)} pages: {total} broken")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
