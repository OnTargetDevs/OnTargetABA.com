"""
Write one static HTML file per blog post so link previews work without JS.

Facebook, LinkedIn and iMessage read only the raw HTML. /blog/posts/<slug>
used to be served by the single blog/post.html template, whose head carries
generic title/description/og tags that JS later fills in. This script copies
the fully built template (run it after bake-header.py and optimize-pages.py)
to blog/posts/<slug>.html for every post in assets/blog/index.json, with the
post's own title, description, canonical, og:* and twitter:* already in the
head. The body and every script are byte-identical to blog/post.html, so the
page renders exactly as before. Slugs with no file get blog/posts/404.html,
an unchanged copy of the template, which shows its "Post not found" page.
_redirects must not rewrite /blog/posts/*: on CF Pages that rule beats a
static file at the same path.

Stdlib only. Idempotent: blog/posts/*.html is rebuilt from scratch each run.
Build output; blog/posts/ is git-ignored.
"""
from __future__ import annotations

import html
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "blog" / "post.html"
INDEX_JSON = ROOT / "assets" / "blog" / "index.json"
OUT_DIR = ROOT / "blog" / "posts"
ORIGIN = "https://ontargetaba.com"
DEFAULT_OG_IMAGE = ORIGIN + "/assets/images/og-default-2026.png"
SLUG_RE = re.compile(r"[a-z0-9][a-z0-9-]*")


def esc(value: str) -> str:
    return html.escape(value, quote=True)


def set_meta_content(head: str, meta_id: str, value: str) -> str:
    """Replace content="..." on the single <meta id="meta_id"> tag."""
    tag_re = re.compile(r'<meta\b[^>]*\bid="' + re.escape(meta_id) + r'"[^>]*>')
    tags = tag_re.findall(head)
    if len(tags) != 1:
        raise SystemExit(f"build-blog-pages: expected 1 <meta id={meta_id}>, found {len(tags)}")
    old = tags[0]
    new, n = re.subn(r'\bcontent="[^"]*"', lambda _: f'content="{esc(value)}"', old, count=1)
    if n != 1:
        raise SystemExit(f"build-blog-pages: <meta id={meta_id}> has no content attribute")
    return head.replace(old, new, 1)


def og_image_for(post: dict) -> str:
    hero = (post.get("hero_image") or "").strip()
    if hero.startswith(("https://", "http://")):
        return hero
    if hero.startswith("/") and (ROOT / hero.lstrip("/")).is_file():
        return ORIGIN + hero
    return DEFAULT_OG_IMAGE


def render(head: str, post: dict) -> str:
    slug = post["slug"]
    title = f"{post['title'].strip()} — On Target ABA"
    url = f"{ORIGIN}/blog/posts/{slug}"
    image = og_image_for(post)
    excerpt = (post.get("excerpt") or "").strip()

    head, n = re.subn(r"<title>[^<]*</title>", lambda _: f"<title>{esc(title)}</title>", head, count=1)
    if n != 1:
        raise SystemExit("build-blog-pages: template has no <title>")
    if excerpt:
        head = set_meta_content(head, "seo-description", excerpt)
        head = set_meta_content(head, "seo-og-description", excerpt)
        head = set_meta_content(head, "seo-tw-description", excerpt)
    head = set_meta_content(head, "seo-og-url", url)
    head = set_meta_content(head, "seo-og-title", title)
    head = set_meta_content(head, "seo-og-image", image)
    head = set_meta_content(head, "seo-tw-title", title)
    head = set_meta_content(head, "seo-tw-image", image)
    if image != DEFAULT_OG_IMAGE:
        # The template's fixed 1200x630 hints describe the default card, not a hero photo.
        head = re.sub(r'<meta (?:property|name)="(?:og|twitter):image:(?:width|height)" content="\d+" />\n?', "", head)

    # The template's inline head script reuses #seo-canonical when present.
    og_url_tag = re.search(r'<meta\b[^>]*\bid="seo-og-url"[^>]*>', head).group(0)
    canonical = f'<link rel="canonical" id="seo-canonical" href="{esc(url)}" />'
    return head.replace(og_url_tag, og_url_tag + "\n" + canonical, 1)


def main() -> int:
    started = time.perf_counter()
    template = TEMPLATE.read_text(encoding="utf-8")
    if re.search(r'<link\b[^>]*\brel="canonical"', template):
        raise SystemExit("build-blog-pages: blog/post.html already has a canonical; refusing to add a second")
    head_end = template.find("</head>")
    if head_end < 0:
        raise SystemExit("build-blog-pages: template has no </head>")
    head, rest = template[:head_end], template[head_end:]

    posts = json.loads(INDEX_JSON.read_text(encoding="utf-8")).get("posts", []) or []

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for stale in OUT_DIR.glob("*.html"):
        stale.unlink()

    written = skipped = total_bytes = 0
    for post in posts:
        slug = (post.get("slug") or "").strip()
        if not SLUG_RE.fullmatch(slug) or not (post.get("title") or "").strip():
            print(f"  ! skipped post with unusable slug/title: {slug!r}")
            skipped += 1
            continue
        page = render(head, post) + rest
        data = page.encode("utf-8")
        (OUT_DIR / f"{slug}.html").write_bytes(data)
        written += 1
        total_bytes += len(data)

    # Unknown slugs: CF Pages serves the nearest 404.html, i.e. the unchanged
    # template, whose JS shows "Post not found" and sets noindex.
    (OUT_DIR / "404.html").write_bytes(template.encode("utf-8"))

    elapsed = time.perf_counter() - started
    print(f"  + blog/posts: {written} pages ({total_bytes / 1_048_576:.1f} MiB), "
          f"{skipped} skipped, {elapsed:.2f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
