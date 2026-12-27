#!/usr/bin/env python3
"""Split a URL list into parts for parallel Lighthouse jobs; prints a JSON list of {id, urls}."""
import json, sys
from urllib.parse import urlsplit

MAX_URLS = 40


def split(urls: list[str], max_urls: int = MAX_URLS) -> list[dict]:
    """Keep every address of one path (preview and main) in the same part, so they share a runner."""
    by_path: dict[str, list[str]] = {}
    for u in urls:
        by_path.setdefault(urlsplit(u).path or "/", []).append(u)
    groups = sorted(by_path.values(), key=len, reverse=True)
    n = max(1, -(-len(urls) // max_urls))
    parts: list[list[str]] = [[] for _ in range(n)]
    for g in groups:
        min(parts, key=len).extend(g)
    return [{"id": i + 1, "urls": "\n".join(p)} for i, p in enumerate(parts) if p]


if __name__ == "__main__":
    if sys.argv[1] == "--self-test":
        a = [f"https://x.pages.dev/{i}" for i in range(206)] + [f"https://m.pages.dev/{i}" for i in range(135)]
        out = [p["urls"].split("\n") for p in split(a)]
        assert sorted(sum(out, [])) == sorted(a)
        assert max(map(len, out)) <= MAX_URLS + 1
        for i in range(135):
            assert sum(f"https://x.pages.dev/{i}" in p and f"https://m.pages.dev/{i}" in p for p in out) == 1
        assert split(["https://x.pages.dev/"]) == [{"id": 1, "urls": "https://x.pages.dev/"}]
        print("ok", len(out), "parts", [len(p) for p in out])
    else:
        with open(sys.argv[1]) as f:
            print(json.dumps(split([l.strip() for l in f if l.strip()])))
