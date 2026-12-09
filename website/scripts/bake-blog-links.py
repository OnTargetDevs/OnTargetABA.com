"""Inject every published post as a visible, grouped <details> index into blog.html.

Reads website/assets/blog/index.json (must exist; run build-blog-index.py first).
Finds the <!-- blog-links-start --> / <!-- blog-links-end --> markers in
website/blog.html and replaces the content between them with posts grouped by
their primary category, inside a <details> that is closed by default.

Google indexes content inside <details> elements. The section is fully visible
to sighted users (no clip, no sr-only) and to crawlers — no hidden-links issue.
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


def _esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def main() -> int:
    if not INDEX.exists():
        print("index.json not found — run build-blog-index.py first"); return 1
    idx    = json.loads(INDEX.read_text(encoding="utf-8"))
    posts  = [p for p in (idx.get("posts") or []) if p.get("title") and p.get("slug")]
    if not posts:
        print("No posts found in index.json"); return 1

    # Group by primary category (first value before the comma)
    groups: dict[str, list[dict]] = {}
    uncategorized: list[dict] = []
    for p in posts:
        raw_cat = (p.get("category") or "").strip()
        primary = raw_cat.split(",")[0].strip() if raw_cat else ""
        if primary:
            groups.setdefault(primary, []).append(p)
        else:
            uncategorized.append(p)
    if uncategorized:
        groups["Other"] = uncategorized

    # Sort groups alphabetically; sort posts within each group by title
    lines: list[str] = []
    for cat in sorted(groups.keys()):
        slug_cat = cat.lower().replace(" ", "-").replace("&", "and")
        lines.append(f'          <div class="ba-cat" id="cat-{slug_cat}">')
        lines.append(f'            <h3>{_esc(cat)}</h3>')
        lines.append('            <ul>')
        for p in sorted(groups[cat], key=lambda x: x.get("title", "")):
            href  = BASE + p["slug"]
            title = _esc(p["title"])
            lines.append(f'              <li><a href="{href}">{title}</a></li>')
        lines.append('            </ul>')
        lines.append('          </div>')

    block = "\n".join(lines)

    src = HTML.read_text(encoding="utf-8")
    si  = src.find(START)
    ei  = src.find(END)
    if si == -1 or ei == -1 or si >= ei:
        print("Markers not found in blog.html — nothing to inject"); return 1

    # Update the summary count inside the <details>
    new_src = src[: si + len(START)] + "\n" + block + "\n" + src[ei:]
    # Patch the summary text count if present
    import re
    new_src = re.sub(
        r'(<summary>Browse all )\d+( articles by topic)',
        rf'\g<1>{len(posts)}\g<2>',
        new_src
    )
    # Bake the counts the page JS fills in, so no-JS readers never see "0" or a dash
    topics = {c.strip() for p in posts for c in (p.get("category") or "").split(",") if c.strip()}
    for el_id, n in (("total-count", len(posts)), ("count-all", len(posts)), ("cat-count", len(topics))):
        new_src = re.sub(
            rf'(<span[^>]*\bid="{el_id}"[^>]*>)(?:\d+|&mdash;|—)(</span>)',
            rf'\g<1>{n}\g<2>',
            new_src
        )
    HTML.write_text(new_src, encoding="utf-8")
    n_cats = len(groups)
    print(f"Baked {len(posts)} posts in {n_cats} categories into blog.html.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
