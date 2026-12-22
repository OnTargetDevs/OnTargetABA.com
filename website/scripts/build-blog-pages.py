"""
Write one static HTML file per blog post so link previews work without JS.

Facebook, LinkedIn and iMessage read only the raw HTML. /blog/posts/<slug>
used to be served by the single blog/post.html template, whose head carries
generic title/description/og tags that JS later fills in. This script copies
the fully built template (run it after bake-header.py and optimize-pages.py)
to blog/posts/<slug>.html for every post in assets/blog/index.json, with the
post's own title, description, canonical, og:*, twitter:* and BlogPosting +
BreadcrumbList JSON-LD already in the head.

The body is pre-rendered too, so the post paints complete with no JS and
no loader: the h1, excerpt (trimmed to whole sentences), author/date/read
time, category, breadcrumb, hero image, the article HTML, the table of
contents, share links and three related posts. The markdown is rendered in
one Node run by render-blog-posts.mjs (vendored marked + assets/js/post-shape.js,
the code post.html runs in the browser). Pre-rendered pages drop the loader
markup and the marked/DOMPurify/post-shape script tags; <script id="post-data">
keeps only the slug and frontmatter. If Node fails, a post gets the
head-only page and renders in the browser as before. Slugs with no file get
blog/posts/404.html, an unchanged copy of the template, which shows its
"Post not found" page.
_redirects must not rewrite /blog/posts/*: on CF Pages that rule beats a
static file at the same path.

Stdlib only. Idempotent: blog/posts/*.html is rebuilt from scratch each run.
Build output; blog/posts/ is git-ignored.
"""
from __future__ import annotations

import html
import json
import re
import struct
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "blog" / "post.html"
INDEX_JSON = ROOT / "assets" / "blog" / "index.json"
BLOG_DIR = ROOT / "assets" / "blog"
OUT_DIR = ROOT / "blog" / "posts"
ORIGIN = "https://ontargetaba.com"
# shortcut: share images load from the live new-site host while ontargetaba.com is still WordPress; set to ORIGIN at the cutover.
ASSET_ORIGIN = "https://beta.ontargetaba.com"
DEFAULT_OG_IMAGE = ASSET_ORIGIN + "/assets/images/og-default-2026.png"
SLUG_RE = re.compile(r"[a-z0-9][a-z0-9-]*")
FRONTMATTER_RE = re.compile(r"^---\s*\n([\s\S]*?)\n---\s*\n?([\s\S]*)$")
FM_LINE_RE = re.compile(r"^([a-zA-Z_][a-zA-Z0-9_]*)\s*:\s*(.*)$")
RELATED_KEYS = ("slug", "title", "excerpt", "category", "hero_image")

# Maps blog category strings to 2-3 relevant service/resource page links.
# Posts with compound categories (e.g. "Early Intervention, Parent Resources") union
# all matching entries, capped at 3, deduped in order.
_CATEGORY_LINKS: dict[str, list[tuple[str, str]]] = {
    "ABA Therapy Basics": [
        ("/aba-therapy-guide", "ABA Therapy Guide"),
        ("/our-services", "Our Services"),
        ("/our-process", "How It Works"),
    ],
    "Parent Resources": [
        ("/aba-therapy-guide", "ABA Therapy Guide"),
        ("/how-long-does-aba-therapy-take", "How Long Does ABA Take?"),
        ("/faqs", "Common Questions"),
    ],
    "Getting Started with ABA": [
        ("/our-process", "How It Works"),
        ("/aba-therapy-guide", "ABA Therapy Guide"),
        ("/contact", "Get Started"),
    ],
    "Early Intervention": [
        ("/early-intervention-autism-program", "Early Intervention Program"),
        ("/aba-for-toddlers", "ABA for Toddlers"),
        ("/signs-of-autism-in-toddlers", "Signs of Autism in Toddlers"),
    ],
    "Developmental Milestones": [
        ("/signs-of-autism-in-toddlers", "Signs of Autism in Toddlers"),
        ("/autism-testing", "Autism Evaluation"),
        ("/early-intervention-autism-program", "Early Intervention"),
    ],
    "Insurance & Funding": [
        ("/insurance", "Insurance & Funding"),
        ("/autism-scholarship-program-ohio", "Ohio Autism Scholarship"),
        ("/cost-of-autism-evaluation", "Cost of Autism Evaluation"),
    ],
    "Specialized Programs": [
        ("/autism-testing", "Autism Evaluation"),
        ("/autism-scholarship-program-ohio", "Ohio Autism Scholarship"),
        ("/early-intervention-autism-program", "Early Intervention"),
    ],
    "Community & Events": [
        ("/about", "About On Target ABA"),
        ("/locations", "Our Locations"),
        ("/meet-the-team", "Meet the Team"),
    ],
    "Life at On Target ABA": [
        ("/about", "About On Target ABA"),
        ("/meet-the-team", "Meet the Team"),
        ("/careers", "Join Our Team"),
    ],
}
_DEFAULT_LINKS: list[tuple[str, str]] = [
    ("/aba-therapy-guide", "ABA Therapy Guide"),
    ("/our-process", "How It Works"),
    ("/contact", "Get Started"),
]


def next_step_html(category: str) -> str:
    """Return a 'Learn more' link strip for injection before the post CTA section."""
    if not category:
        return ""
    cats = [c.strip() for c in category.split(",") if c.strip()]
    per_cat = [_CATEGORY_LINKS[c] for c in cats if c in _CATEGORY_LINKS] or [_DEFAULT_LINKS]
    # Round-robin: take one link from each matched category before repeating,
    # so compound posts lead with the most specific link from every topic.
    seen: set[str] = set()
    links: list[tuple[str, str]] = []
    for i in range(max(len(c) for c in per_cat)):
        for cat_links in per_cat:
            if i < len(cat_links):
                href, label = cat_links[i]
                if href not in seen:
                    seen.add(href)
                    links.append((href, label))
            if len(links) >= 3:
                break
        if len(links) >= 3:
            break
    links = links[:3]
    if not links:
        return ""
    items = "".join(
        f'<a href="{esc(href)}" class="btn btn-ghost" style="font-size:.875rem">'
        f'{esc(label)}</a>'
        for href, label in links
    )
    return (
        '<section class="post-next-step" aria-label="Learn more"'
        ' style="margin-top:2.5rem;padding-top:2rem;border-top:1px solid var(--c-line)">'
        '<p style="font-size:.6875rem;text-transform:uppercase;letter-spacing:.1em;'
        'font-weight:600;color:var(--c-mute);margin:0 0 .875rem">Learn more</p>'
        f'<div style="display:flex;flex-wrap:wrap;gap:.5rem">{items}</div>'
        '</section>\n      '
    )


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


def display_image(hero: str) -> str:
    """The 960 px WebP that build-blog-hero-webp.py wrote beside a hero, else the hero itself."""
    if hero.startswith("/") and "." in hero.rsplit("/", 1)[-1]:
        webp = hero.rsplit(".", 1)[0] + "-960.webp"
        if (ROOT / webp.lstrip("/")).is_file():
            return webp
    return hero


def sub_once(text: str, old: str, new: str, what: str) -> str:
    if text.count(old) != 1:
        raise SystemExit(f"build-blog-pages: expected 1 {what} in blog/post.html, found {text.count(old)}")
    return text.replace(old, new, 1)


def parse_post(md_text: str) -> tuple[dict, str]:
    """Same frontmatter rules as parseFrontmatter() in blog/post.html."""
    md_text = md_text.replace("\r\n", "\n")
    m = FRONTMATTER_RE.match(md_text)
    if not m:
        return {}, md_text
    meta = {}
    for line in m.group(1).split("\n"):
        kv = FM_LINE_RE.match(line)
        if not kv:
            continue
        v = kv.group(2).strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
            v = v[1:-1]
        meta[kv.group(1)] = v
    return meta, m.group(2)


def pick_related(posts: list[dict], post: dict) -> list[dict]:
    """Same category nearest in date, then the newest others (as post.html)."""
    def day(p: dict) -> str:
        return (p.get("date") or "")[:10]

    def ordinal(p: dict) -> int:
        d = day(p)
        try:
            y, mo, da = (int(x) for x in d.split("-"))
            return y * 372 + mo * 31 + da
        except ValueError:
            return 0

    here = ordinal(post)
    others = [p for p in posts if p.get("slug") != post["slug"] and (p.get("title") or "").strip()]
    cat = post.get("category")
    same = sorted((p for p in others if cat and p.get("category") == cat), key=lambda p: abs(ordinal(p) - here))
    same_slugs = {p["slug"] for p in same}
    rest = sorted((p for p in others if p.get("slug") not in same_slugs), key=day, reverse=True)
    return [{k: p.get(k, "") for k in RELATED_KEYS} for p in (same + rest)[:3]]


def json_for_script(value) -> str:
    """JSON that is safe inside a <script> element."""
    return (json.dumps(value, ensure_ascii=False, separators=(",", ":"))
            .replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"))


def format_date(iso: str) -> str:
    try:
        y, m, d = (int(x) for x in iso[:10].split("-"))
        months = ["January", "February", "March", "April", "May", "June", "July",
                  "August", "September", "October", "November", "December"]
        return f"{months[m - 1]} {d}, {y}"
    except (ValueError, IndexError):
        return iso


def read_image_dims(path: Path) -> tuple[int, int] | None:
    """Return (width, height) from a local image file; None on failure. No external deps."""
    try:
        with open(path, "rb") as f:
            hdr = f.read(32)
        if hdr[:8] == b"\x89PNG\r\n\x1a\n":
            return struct.unpack(">II", hdr[16:24])
        if hdr[:4] == b"RIFF" and hdr[8:12] == b"WEBP":
            chunk_id = hdr[12:16]
            with open(path, "rb") as f:
                f.seek(20)
                data = f.read(16)
            if chunk_id == b"VP8 " and data[3:6] == b"\x9d\x01\x2a":
                return struct.unpack("<H", data[6:8])[0] & 0x3FFF, struct.unpack("<H", data[8:10])[0] & 0x3FFF
            if chunk_id == b"VP8L" and data[0] == 0x2F:
                val = struct.unpack("<I", data[1:5])[0]
                return (val & 0x3FFF) + 1, ((val >> 14) & 0x3FFF) + 1
            if chunk_id == b"VP8X":
                w = struct.unpack("<I", data[4:7] + b"\x00")[0] + 1
                h = struct.unpack("<I", data[7:10] + b"\x00")[0] + 1
                return w, h
        if hdr[:2] == b"\xff\xd8":
            with open(path, "rb") as f:
                raw = f.read(65536)
            pos = 2
            while pos < len(raw) - 3:
                if raw[pos] != 0xFF:
                    break
                m = raw[pos + 1]
                if m in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB):
                    return (raw[pos + 7] << 8) | raw[pos + 8], (raw[pos + 5] << 8) | raw[pos + 6]
                if m == 0xD9:
                    break
                if 0xD0 <= m <= 0xD8:
                    pos += 2
                    continue
                if pos + 3 >= len(raw):
                    break
                pos += 2 + ((raw[pos + 2] << 8) | raw[pos + 3])
        return None
    except Exception:
        return None


def count_words(body: str) -> int:
    """Approximate word count from raw markdown body."""
    text = re.sub(r"```[\s\S]*?```|`[^`]*`", " ", body)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", text)
    text = re.sub(r"\[[^\]]*\]\([^)]*\)", " ", text)
    text = re.sub(r"[*_#~>|]", " ", text)
    return len(text.split())


_OG_DEFAULT_DIMS = (1200, 630)


def _image_objects(image: str, hero_dims: tuple[int, int] | None) -> list[dict]:
    """Return a list of schema.org ImageObjects for a BlogPosting."""
    def _obj(url: str, dims: tuple[int, int] | None) -> dict:
        d: dict = {"@type": "ImageObject", "url": url}
        if dims:
            d["width"], d["height"] = dims
        return d

    if image == DEFAULT_OG_IMAGE:
        return [_obj(image, _OG_DEFAULT_DIMS)]
    return [_obj(image, hero_dims), _obj(DEFAULT_OG_IMAGE, _OG_DEFAULT_DIMS)]


def jsonld_for(meta: dict, url: str, image: str,
               image_dims: tuple[int, int] | None = None,
               word_count: int | None = None) -> str:
    title = meta.get("title", "").strip()
    published = meta.get("date", "")
    modified = meta.get("modified") or meta.get("updated") or published
    posting = {
        "@type": "BlogPosting",
        "@id": url + "#article",
        "headline": title,
        "description": meta.get("excerpt", ""),
        "datePublished": published,
        "dateModified": modified,
        "author": {"@type": "Organization", "name": meta.get("author") or "On Target ABA", "url": ORIGIN + "/"},
        "publisher": {
            "@type": "Organization",
            "name": "On Target ABA",
            "logo": {"@type": "ImageObject", "url": ORIGIN + "/assets/images/logo-2026.png"},
        },
        "mainEntityOfPage": {"@type": "WebPage", "@id": url},
        "url": url,
        "image": _image_objects(image, image_dims),
        "inLanguage": "en-US",
    }
    if meta.get("category"):
        posting["articleSection"] = meta["category"]
    if word_count:
        posting["wordCount"] = word_count
    crumbs = {
        "@type": "BreadcrumbList",
        "@id": url + "#breadcrumb",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": ORIGIN + "/"},
            {"@type": "ListItem", "position": 2, "name": "Blog", "item": ORIGIN + "/blog"},
            {"@type": "ListItem", "position": 3, "name": title, "item": url},
        ],
    }
    return json_for_script({"@context": "https://schema.org", "@graph": [posting, crumbs]})


def related_html(picks: list[dict]) -> str:
    """Same cards as renderRelated() in blog/post.html."""
    cards = []
    for p in picks[:3]:
        thumb = (f'<div class="thumb"><img src="{esc(display_image(p["hero_image"]))}" alt="" loading="lazy" decoding="async" '
                 f'width="400" height="225"></div>') if p.get("hero_image") else ""
        cat = f'<div class="cat">{esc(p["category"])}</div>' if p.get("category") else ""
        exc = f'<p>{esc(p["excerpt"])}</p>' if p.get("excerpt") else ""
        cards.append(f'<a href="/blog/posts/{quote(p["slug"])}" class="related-card">{thumb}<div class="body">'
                     f'{cat}<h3>{esc(p.get("title", ""))}</h3>{exc}<div class="more">Read article &rarr;</div></div></a>')
    return "".join(cards)


def render_body(rest: str, post: dict, meta: dict, art: dict, related: list[dict]) -> str:
    """Write the rendered article, header, TOC, share links and related posts into the page."""
    title = (meta.get("title") or post["title"]).strip()
    hero = (meta.get("hero_image") or "").strip()
    url = f"{ORIGIN}/blog/posts/{post['slug']}"
    a, b = rest.find("<!-- loading-start"), rest.find("<!-- loading-end -->")
    if a < 0 or b < a:
        raise SystemExit("build-blog-pages: blog/post.html has no loading-start/loading-end markers")
    rest = rest[:a] + rest[b + len("<!-- loading-end -->"):]
    rest = sub_once(rest, '<article id="article" class="hidden"', '<article id="article"', "#article")
    rest = sub_once(rest, '<h1 id="post-title" class="post-title"></h1>',
                    f'<h1 id="post-title" class="post-title">{esc(title)}</h1>', "#post-title")
    excerpt = art.get("excerpt") or ""
    rest = sub_once(rest, '<p id="post-excerpt" class="post-excerpt"></p>',
                    f'<p id="post-excerpt" class="post-excerpt">{esc(excerpt)}</p>' if excerpt
                    else '<p id="post-excerpt" class="post-excerpt" hidden></p>', "#post-excerpt")
    rest = sub_once(rest, '<div id="post-content" class="post-prose"></div>',
                    f'<div id="post-content" class="post-prose" data-prerendered>{art["html"]}</div>', "#post-content")
    if art.get("toc_html"):
        rest = sub_once(rest, '<div class="toc-side" id="toc-side" hidden>', '<div class="toc-side" id="toc-side">', "#toc-side")
        rest = sub_once(rest, '<nav id="toc-nav" aria-label="Table of contents"></nav>',
                        f'<nav id="toc-nav" aria-label="Table of contents">{art["toc_html"]}</nav>', "#toc-nav")
        rest = sub_once(rest, '<details id="toc-mobile" class="toc-mobile" hidden>', '<details id="toc-mobile" class="toc-mobile">', "#toc-mobile")
        rest = sub_once(rest, '<nav id="toc-mobile-nav" aria-label="Table of contents"></nav>',
                        f'<nav id="toc-mobile-nav" aria-label="Table of contents">{art["toc_html"]}</nav>', "#toc-mobile-nav")
    shares = {
        "share-fb": "https://www.facebook.com/sharer/sharer.php?u=" + quote(url, safe=""),
        "share-tw": "https://twitter.com/intent/tweet?url=" + quote(url, safe="") + "&text=" + quote(title, safe=""),
        "share-li": "https://www.linkedin.com/sharing/share-offsite/?url=" + quote(url, safe=""),
    }
    if meta.get("source_url"):
        shares["post-source"] = meta["source_url"]
    else:
        # No source address: drop the link rather than leave it pointing at "#".
        rest = sub_once(rest, '<a id="post-source" href="#" class="post-source link-uline" target="_blank" rel="noopener">Originally published on ontargetaba.com</a>', "", "#post-source")
    for el_id, href in shares.items():
        rest = sub_once(rest, f'<a id="{el_id}" href="#"', f'<a id="{el_id}" href="{esc(href)}"', f"#{el_id}")
    if art.get("summary_html"):
        rest = sub_once(rest, '<section id="rail-summary" class="rail-card rail-summary" aria-label="Key takeaways" hidden>',
                        '<section id="rail-summary" class="rail-card rail-summary" aria-label="Key takeaways">', "#rail-summary")
        rest = sub_once(rest, '<div id="rail-summary-body" class="rail-summary-body"></div>',
                        f'<div id="rail-summary-body" class="rail-summary-body">{art["summary_html"]}</div>', "#rail-summary-body")
    if related:
        items = "".join(f'<li><a href="/blog/posts/{quote(p["slug"])}">{esc(p.get("title", ""))}</a></li>' for p in related[:3])
        rest = sub_once(rest, '<nav id="rail-related" class="rail-card rail-related" aria-label="Keep reading" hidden>',
                        '<nav id="rail-related" class="rail-card rail-related" aria-label="Keep reading">', "#rail-related")
        rest = sub_once(rest, '<ul id="rail-related-list"></ul>', f'<ul id="rail-related-list">{items}</ul>', "#rail-related-list")
        rest = sub_once(rest, 'aria-labelledby="related-heading" hidden>', 'aria-labelledby="related-heading">', "#related-section")
        rest = sub_once(rest, '<div id="related-grid" class="related-grid"></div>',
                        f'<div id="related-grid" class="related-grid">{related_html(related)}</div>', "#related-grid")
    for src in ("/assets/vendor/marked-", "/assets/vendor/purify-", "/assets/js/post-shape.js"):
        # optimize-pages.py may have appended a ?v= cache-bust to the src.
        rest, n = re.subn(r'<script src="' + re.escape(src) + r'[^"]*" defer></script>\n?', "", rest)
        if n != 1:
            raise SystemExit(f"build-blog-pages: expected 1 <script src={src}...> in blog/post.html, found {n}")
    if meta.get("author"):
        rest = sub_once(rest, '<span id="post-author" class="post-author">On Target ABA</span>',
                        f'<span id="post-author" class="post-author">{esc(meta["author"])}</span>', "#post-author")
    if meta.get("date"):
        rest = sub_once(rest, '<time id="post-date" data-sep datetime=""></time>',
                        f'<time id="post-date" data-sep datetime="{esc(meta["date"])}">{esc(format_date(meta["date"]))}</time>',
                        "#post-date")
    if meta.get("read_time"):
        rest = sub_once(rest, '<span id="post-read-time" data-sep hidden><span data-rt></span></span>',
                        f'<span id="post-read-time" data-sep><span data-rt>{esc(meta["read_time"])}</span></span>',
                        "#post-read-time")
    if meta.get("category"):
        rest = sub_once(rest, '<span id="post-category" class="eyebrow" hidden><span class="dot"></span> <span data-cat></span></span>',
                        f'<span id="post-category" class="eyebrow"><span class="dot"></span> <span data-cat>{esc(meta["category"])}</span></span>',
                        "#post-category")
    if hero:
        rest = sub_once(rest, '<figure id="post-hero-wrap" class="post-hero-figure" hidden>',
                        '<figure id="post-hero-wrap" class="post-hero-figure">', "#post-hero-wrap")
        # The hero is the LCP element on phones: fetch it first (not "low", which the
        # empty template keeps). data-hero tells the page JS the WebP stands for hero_image.
        rest = sub_once(rest, '<img id="post-hero-img" alt="" width="1024" height="576" fetchpriority="low" decoding="async">',
                        f'<img id="post-hero-img" src="{esc(display_image(hero))}" data-hero="{esc(hero)}" alt="{esc(title)}" '
                        'width="1024" height="576" fetchpriority="high">', "#post-hero-img")
    crumb = 'aria-current="page">Article</span>'
    if rest.count(crumb) == 1:
        rest = rest.replace(crumb, f'aria-current="page">{esc(title)}</span>', 1)
    nextstep = next_step_html(meta.get("category", ""))
    if nextstep and rest.count("<!-- CTA -->") == 1:
        rest = rest.replace("<!-- CTA -->", nextstep + "<!-- CTA -->", 1)
    data = {"slug": post["slug"], "meta": meta}
    return sub_once(rest, "<!-- post-data -->",
                    f'<script id="post-data" type="application/json">{json_for_script(data)}</script>',
                    "<!-- post-data --> marker")


def og_image_for(post: dict) -> str:
    hero = (post.get("hero_image") or "").strip()
    if hero.startswith(("https://", "http://")):
        return hero
    if hero.startswith("/") and (ROOT / hero.lstrip("/")).is_file():
        return ASSET_ORIGIN + hero
    return DEFAULT_OG_IMAGE


def render(head: str, post: dict, meta: dict,
           word_count: int | None = None, image_dims: tuple[int, int] | None = None) -> str:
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
        # The template's fixed 1200x630 hints describe the default card: use the hero's real size, or drop them.
        if image_dims:
            w, h = image_dims
            head = re.sub(r'(<meta (?:property|name)="(?:og|twitter):image:width" content=")\d+(" />)', lambda m: f"{m.group(1)}{w}{m.group(2)}", head)
            head = re.sub(r'(<meta (?:property|name)="(?:og|twitter):image:height" content=")\d+(" />)', lambda m: f"{m.group(1)}{h}{m.group(2)}", head)
        else:
            head = re.sub(r'<meta (?:property|name)="(?:og|twitter):image:(?:width|height)" content="\d+" />\n?', "", head)

    for meta_id, key in (("seo-article-pub", "date"), ("seo-og-article-pub", "date"),
                         ("seo-article-author", "author"), ("seo-og-article-author", "author"),
                         ("seo-article-section", "category"), ("seo-og-article-section", "category")):
        if meta.get(key):
            head = set_meta_content(head, meta_id, meta[key])
    modified = meta.get("modified") or meta.get("updated") or meta.get("date")
    if modified:
        head = set_meta_content(head, "seo-article-mod", modified)
        head = set_meta_content(head, "seo-og-article-mod", modified)

    head, n = re.subn(r'(<script id="seo-jsonld" type="application/ld\+json">)[^<]*(</script>)',
                      lambda m: m.group(1) + jsonld_for({**meta, "title": meta.get("title") or post["title"]}, url, image,
                                                        image_dims=image_dims, word_count=word_count) + m.group(2),
                      head, count=1)
    if n != 1:
        raise SystemExit("build-blog-pages: template has no #seo-jsonld script")

    # The template's inline head script reuses #seo-canonical when present.
    og_url_tag = re.search(r'<meta\b[^>]*\bid="seo-og-url"[^>]*>', head).group(0)
    canonical = f'<link rel="canonical" id="seo-canonical" href="{esc(url)}" />'
    head = head.replace(og_url_tag, og_url_tag + "\n" + canonical, 1)
    if not meta:
        return head
    # Pre-rendered: post.html's CSS shows the article and hides the loader.
    return sub_once(head, '<html lang="en">', '<html lang="en" class="post-ready">', '<html lang="en">')


def render_articles(sources: dict[str, tuple[dict, str]]) -> dict[str, dict]:
    """Markdown -> article HTML for every post, in one Node run (render-blog-posts.mjs)."""
    if not sources:
        return {}
    payload = json.dumps([{"slug": s, "meta": m, "body": b} for s, (m, b) in sources.items()], ensure_ascii=False)
    try:
        proc = subprocess.run(["node", str(ROOT / "scripts" / "render-blog-posts.mjs")],
                              input=payload.encode("utf-8"), capture_output=True, timeout=300, check=True)
        out = json.loads(proc.stdout.decode("utf-8"))
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        detail = getattr(exc, "stderr", b"") or b""
        print(f"  ! WARNING: article pre-render failed ({exc}); posts fall back to rendering in the browser. "
              f"{detail.decode('utf-8', 'replace')[-800:]}")
        return {}
    if out.get("raw_html_escaped"):
        print(f"  ! {out['raw_html_escaped']} raw HTML block(s) in post markdown were escaped (shown as text)")
    return out.get("posts", {})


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

    usable, sources = [], {}
    for post in posts:
        slug = (post.get("slug") or "").strip()
        if not SLUG_RE.fullmatch(slug) or not (post.get("title") or "").strip():
            print(f"  ! skipped post with unusable slug/title: {slug!r}")
            continue
        usable.append(post)
        md_path = BLOG_DIR / f"{slug}.md"
        if md_path.is_file():
            sources[slug] = parse_post(md_path.read_text(encoding="utf-8"))
        else:
            print(f"  ! {slug}: no assets/blog/{slug}.md; writing the head-only page")

    rendered = render_articles(sources)
    written = total_bytes = 0
    skipped = len(posts) - len(usable)
    for post in usable:
        slug = post["slug"].strip()
        hero = (post.get("hero_image") or "").strip()
        image_dims: tuple[int, int] | None = None
        if hero.startswith("/"):
            hero_path = ROOT / hero.lstrip("/")
            if hero_path.is_file():
                image_dims = read_image_dims(hero_path)
        art = rendered.get(slug)
        if art is not None:
            meta = sources[slug][0]
            word_count = count_words(sources[slug][1]) or None
            page = render(head, post, meta, word_count=word_count, image_dims=image_dims) + render_body(rest, post, meta, art, pick_related(posts, post))
        else:
            # No article HTML: the template's JS fetches and renders the post.
            page = render(head, post, {}, image_dims=image_dims) + rest
        data = page.encode("utf-8")
        (OUT_DIR / f"{slug}.html").write_bytes(data)
        written += 1
        total_bytes += len(data)

    # Unknown slugs: CF Pages serves the nearest 404.html, i.e. the unchanged
    # template, whose JS shows "Post not found" and sets noindex.
    (OUT_DIR / "404.html").write_bytes(template.encode("utf-8"))

    elapsed = time.perf_counter() - started
    print(f"  + blog/posts: {written} pages, {len(rendered)} pre-rendered "
          f"({total_bytes / 1_048_576:.1f} MiB), {skipped} skipped, {elapsed:.2f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
