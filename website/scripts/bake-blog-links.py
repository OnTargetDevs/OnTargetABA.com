"""Inject every published post as a crawler-visible <a> link into blog.html.

Reads website/assets/blog/index.json (must exist; run build-blog-index.py first).
Finds the <!-- blog-links-start --> / <!-- blog-links-end --> markers in
website/blog.html and replaces the content between them with a <ul> of links.

This makes all posts discoverable by search-engine crawlers and no-JS readers
without changing the JS-rendered card UI that sighted users see.
"""
from __future__ import annotations
import json
from pathlib import Path

ROOT    = Path(__file__).parent.parent          # website/
INDEX   = ROOT / "assets" / "blog" / "index.json"
HTML    = ROOT / "blog.html"
START   = "<!-- blog-links-start -->"
END     = "<!-- blog-links-end -->"
BASE    = "/blog/posts/"


def main() -> int:
    if not INDEX.exists():
        print("index.json not found — run build-blog-index.py first"); return 1
    idx    = json.loads(INDEX.read_text(encoding="utf-8"))
    posts  = [p for p in (idx.get("posts") or []) if p.get("title") and p.get("slug")]
    if not posts:
        print("No posts found in index.json"); return 1

    src = HTML.read_text(encoding="utf-8")
    si  = src.find(START)
    ei  = src.find(END)
    if si == -1 or ei == -1 or si >= ei:
        print("Markers not found in blog.html — nothing to inject"); return 1

    items = ["  <ul>"]
    for p in posts:
        slug  = p["slug"]
        title = p["title"].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        items.append(f'    <li><a href="{BASE}{slug}">{title}</a></li>')
    items.append("  </ul>")
    block = "\n".join(items)

    new_src = src[: si + len(START)] + "\n" + block + "\n" + src[ei:]
    HTML.write_text(new_src, encoding="utf-8")
    print(f"Baked {len(posts)} post links into blog.html.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
