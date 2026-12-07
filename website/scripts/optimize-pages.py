"""
Page-load optimization sweep. Idempotent.

For every HTML page under website/ (excluding /admin/ which doesn't need
prefetch/transition niceties), this script does these things:

1. Swap the Tailwind CDN <script> for the self-hosted vendored copy at
   /assets/vendor/tailwind.js (production-warning already patched out at
   download time).

2. Inline the contents of assets/data/header.json and footer.json into
   each page as <script type="application/json"> blocks. header.js and
   footer.js read these synchronously — removes the network round-trip
   from every page load and lets the nav paint before app.js even
   downloads.

3. Add <meta name="view-transition" content="same-origin"> so Chromium
   browsers cross-fade between pages instead of white-flashing.

4. Inject speculation rules that prefetch the highest-value next
   destinations (Contact, Our Services, Autism Testing, Locations) when a
   visitor hovers or presses a link to them. Skips the current page.
   /blog and the blog post template also prefetch /blog/posts/*.

Idempotent — re-injectable blocks are wrapped in
<!-- auto-perf-start --> / <!-- auto-perf-end --> markers and stripped
before re-injection. Safe to run as part of build.sh.
"""
from __future__ import annotations
import json
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).parent.parent

# Pages to consider for prefetch. Mapped to absolute paths so they work
# from any depth (blog/post.html, for example).
PREFETCH_TARGETS = [
    "/contact.html",
    "/our-services.html",
    "/autism-testing.html",
    "/locations.html",
]


def load_json_safe(rel_path: str) -> str:
    """Read a JSON file and return its compact serialization with `<`
    escaped, so it's safe to drop verbatim inside an HTML <script> tag."""
    try:
        with (ROOT / rel_path).open(encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return "null"
    return json.dumps(data, separators=(",", ":")).replace("<", "\\u003c")


HEADER_DATA = load_json_safe("assets/data/header.json")
FOOTER_DATA = load_json_safe("assets/data/footer.json")
WIDGET_DATA = load_json_safe("assets/data/widget.json")


def cache_bust_tag() -> str:
    """Short identifier appended as ?v=... to versioned asset URLs so
    each deploy invalidates the CF/browser cache for JS/CSS. CF Pages
    sets CF_PAGES_COMMIT_SHA in the build env; for local dev we fall
    back to git rev-parse, then to a literal 'dev' (which keeps caching
    working in normal-development too)."""
    sha = os.environ.get("CF_PAGES_COMMIT_SHA")
    if sha:
        return sha[:8]
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--short=8", "HEAD"],
            capture_output=True, text=True, cwd=str(ROOT.parent), timeout=4,
        )
        if out.returncode == 0 and out.stdout.strip():
            return out.stdout.strip()
    except Exception:
        pass
    return "dev"


CACHE_BUST = cache_bust_tag()

# Asset URLs that should have ?v=<sha> appended for cache invalidation.
# Note: we only bust the in-repo assets, not third-party CDNs.
VERSIONED_ASSETS_RE = re.compile(
    r'((?:href|src)=")(/?assets/(?:js|css|vendor)/[a-zA-Z0-9._/-]+\.(?:js|css|mjs))(\?[^"]*)?(")'
)


def add_cache_bust(text: str) -> tuple[str, int]:
    n = 0
    def replace(m):
        nonlocal n
        n += 1
        attr_open, path, _existing_query, attr_close = m.group(1), m.group(2), m.group(3), m.group(4)
        # Normalize to an absolute path so nested routes (e.g. the
        # /blog/posts/{slug} rewrite, which sets <base href="/blog/">)
        # don't resolve assets relative to the current URL.
        if not path.startswith("/"):
            path = "/" + path
        return f"{attr_open}{path}?v={CACHE_BUST}{attr_close}"
    return VERSIONED_ASSETS_RE.sub(replace, text), n


def load_head_scripts() -> str:
    """Return the raw HTML the admin pasted into head-scripts.json."""
    try:
        with (ROOT / "assets/data/head-scripts.json").open(encoding="utf-8") as f:
            data = json.load(f)
        return (data.get("scripts") or "").strip()
    except FileNotFoundError:
        return ""


HEAD_SCRIPTS = load_head_scripts()

START = "<!-- auto-perf-start -->"
END = "<!-- auto-perf-end -->"

TAILWIND_CDN_RE = re.compile(
    r'<script\s+src="https://cdn\.tailwindcss\.com"\s*>\s*</script>'
)
TAILWIND_LOCAL = '<script src="/assets/vendor/tailwind.js"></script>'

# Public pages use a PRECOMPILED Tailwind stylesheet instead of the runtime
# (CDN) JIT. Remove the runtime <script> + the now-dead inline
# `tailwind.config = {...}` block, and link the compiled stylesheet
# (scripts/build-tailwind.mjs, committed to the repo) immediately AFTER
# app.css.
#
# Order matters: the runtime CDN appended its generated <style> to <head>
# AFTER the static app.css <link>, so Tailwind utilities won conflicts with
# app.css (e.g. `.tracking-tight` beating `.font-display`'s letter-spacing).
# Linking the compiled CSS before app.css would silently flip that cascade
# and reflow headings. So we re-place the link right after app.css to keep
# the exact same winner — the site renders byte-for-byte the same.
# Idempotent: the existing link (any position) is removed and re-inserted.
TAILWIND_RUNTIME_RE = re.compile(
    r'\s*<script\s+src="/assets/vendor/tailwind\.js(?:\?[^"]*)?"\s*>\s*</script>'
)
TAILWIND_CSS_LINK = '<link rel="stylesheet" href="/assets/css/tailwind.css">'
TAILWIND_CSS_LINK_RE = re.compile(
    r'\s*<link\s+rel="stylesheet"\s+href="/assets/css/tailwind\.css(?:\?[^"]*)?"\s*/?>'
)
TAILWIND_CONFIG_RE = re.compile(
    r'\s*<script>\s*tailwind\.config\b.*?</script>', re.DOTALL
)
APP_CSS_LINK_RE = re.compile(
    r'<link\s+rel="stylesheet"\s+href="/assets/css/app\.css(?:\?[^"]*)?"\s*/?>'
)

PERF_BLOCK_RE = re.compile(
    rf"\s*{re.escape(START)}.*?{re.escape(END)}\s*", re.DOTALL
)


def build_perf_block(page_path: str) -> str:
    # header.js / footer.js / app.js read their data from these inlined
    # script blocks. Removes per-page fetch round-trips and lets the nav
    # paint as soon as the script tags are parsed.
    lines = [
        START,
        '<meta name="view-transition" content="same-origin">',
        # No CLS reserve for #site-header any more: scripts/bake-header.py
        # puts the real header in the HTML, so there is no empty slot.
        # PWA + favicon / touch icons. The PNG variants come from the
        # legacy WordPress favicon (real branded mark, not the generic
        # bullseye). Browsers pick the appropriate size; SVG fallback
        # for crisp scaling on supported browsers.
        '<link rel="manifest" href="/manifest.json">',
        '<link rel="icon" type="image/png" sizes="32x32" href="/assets/images/favicon-2026-32x32.png">',
        '<link rel="icon" type="image/png" sizes="192x192" href="/assets/images/favicon-2026-192x192.png">',
        '<link rel="icon" type="image/svg+xml" href="/assets/images/favicon-2026.svg">',
        '<link rel="apple-touch-icon" sizes="270x270" href="/assets/images/favicon-2026-270x270.png">',
        '<link rel="shortcut icon" href="/favicon.ico">',
        # Warm DNS+TLS for Jotform, which a form page will hit later. process()
        # drops these on pages that embed no Jotform. (The LeadTrap prefetch was
        # removed: LeadTrap has been off site-wide since 2026-11-10.)
        '<link rel="preconnect" href="https://form.jotform.com" crossorigin>',
        '<link rel="preconnect" href="https://cdn.jotfor.ms" crossorigin>',
        f'<script id="ota-header-data" type="application/json">{HEADER_DATA}</script>',
        f'<script id="ota-footer-data" type="application/json">{FOOTER_DATA}</script>',
        f'<script id="ota-widget-data" type="application/json">{WIDGET_DATA}</script>',
    ]
    # Speculation rules, not <link rel="prefetch">: eager prefetches started
    # with the hero image and fonts, and each .html URL answered with a
    # redirect, so every page view fetched 8 extra documents (~70 KB) before
    # its first paint. "moderate" prefetches a target when the visitor
    # hovers or presses a link to it. Matches both /contact and /contact.html.
    targets = [t for t in PREFETCH_TARGETS if t != page_path]
    matches = [t[:-len(".html")] + "{.html}?" for t in targets]
    # The blog list and every post (blog/posts/* are copies of blog/post.html)
    # also prefetch the post a visitor hovers or presses, so it opens at once.
    if page_path in ("/blog.html", "/blog/post.html"):
        matches.append("/blog/posts/*")
    if matches:
        rules = {"prefetch": [{
            "source": "document",
            "where": {"href_matches": matches},
            "eagerness": "moderate",
        }]}
        lines.append(f'<script type="speculationrules">{json.dumps(rules, separators=(",", ":"))}</script>')
    # Admin-pasted scripts (GA, GTag, FB Pixel, etc.) go LAST so they
    # have access to any DOM in head that earlier perf-block items set up.
    if HEAD_SCRIPTS:
        lines.append("<!-- auto-perf head-scripts start -->")
        lines.append(HEAD_SCRIPTS)
        lines.append("<!-- auto-perf head-scripts end -->")
    lines.append(END)
    return "\n".join(lines)


def page_path_for(html_file: Path) -> str:
    """
    Map a filesystem path to its absolute URL path so we can skip the
    self-prefetch entry. website/contact.html -> /contact.html.
    """
    rel = html_file.relative_to(ROOT).as_posix()
    return "/" + rel


def process(html_file: Path) -> tuple[bool, list[str]]:
    text = html_file.read_text(encoding="utf-8")
    changes: list[str] = []
    new_text = text

    # 1. Tailwind CDN -> local vendor (legacy pages that still carry the CDN)
    if TAILWIND_CDN_RE.search(new_text):
        new_text, n = TAILWIND_CDN_RE.subn(TAILWIND_LOCAL, new_text)
        if n:
            changes.append(f"tailwind-cdn:{n}")

    # 1b. Runtime Tailwind JIT -> precompiled stylesheet linked AFTER
    # app.css (see cascade note above). Public pages only; admin keeps the
    # runtime (see process_tailwind_only). Remove the runtime script, the
    # dead inline config, and any existing tailwind.css link, then re-insert
    # the link directly after app.css. Idempotent.
    had_runtime = bool(TAILWIND_RUNTIME_RE.search(new_text))
    if had_runtime:
        new_text = TAILWIND_RUNTIME_RE.sub("", new_text)
    if TAILWIND_CONFIG_RE.search(new_text):
        new_text, n = TAILWIND_CONFIG_RE.subn("", new_text)
        if n:
            changes.append(f"tailwind-config-strip:{n}")
    # Pull any existing compiled-CSS link so we can re-place it deterministically.
    new_text = TAILWIND_CSS_LINK_RE.sub("", new_text)
    m = APP_CSS_LINK_RE.search(new_text)
    if m:
        new_text = new_text[: m.end()] + "\n" + TAILWIND_CSS_LINK + new_text[m.end():]
        if had_runtime:
            changes.append("tailwind-css:1")

    # 2. Add ?v=<sha> cache-bust to in-repo JS/CSS so CF + browser
    # cache invalidates per deploy. Idempotent — replaces any existing
    # ?v=... param on the same URL with the current sha.
    new_text, busted = add_cache_bust(new_text)
    if busted:
        changes.append(f"cache-bust:{busted}")

    # 3/4/5. Wipe any prior perf block, then re-inject before </head>
    new_text = PERF_BLOCK_RE.sub("\n", new_text)

    if "</head>" not in new_text:
        # No head close — skip entirely (admin sub-pages may use partials)
        if changes:
            html_file.write_text(new_text, encoding="utf-8")
        return (bool(changes), changes)

    block = build_perf_block(page_path_for(html_file))
    # Skip icon/manifest links the page already declares itself, so the head
    # does not carry the same favicon twice. Pages without their own (ad
    # landing pages, thank-you) still get the full set.
    def _already_declared(line: str) -> bool:
        if not re.match(r'<link rel="(?:icon|apple-touch-icon|shortcut icon|manifest)"', line):
            return False
        href = re.search(r'href="([^"]+)"', line)
        return bool(href) and f'href="{href.group(1)}"' in new_text
    block = "\n".join(l for l in block.split("\n") if not _already_declared(l))
    # Jotform preconnects only help pages that load a Jotform; elsewhere they
    # open two idle third-party connections on every visit.
    if not re.search(r"jotform\.com|jotfor\.ms", new_text, re.I):
        block = "\n".join(l for l in block.split("\n")
                          if not re.match(r'<link rel="preconnect" href="https://(?:form\.jotform\.com|cdn\.jotfor\.ms)"', l))
    new_text = new_text.replace("</head>", f"  {block}\n</head>", 1)
    changes.append("perf-block")

    if new_text != text:
        html_file.write_text(new_text, encoding="utf-8")
        return (True, changes)
    return (False, changes)


def process_tailwind_only(html_file: Path) -> bool:
    """Admin pages get the Tailwind swap but not the perf block."""
    text = html_file.read_text(encoding="utf-8")
    new_text, n = TAILWIND_CDN_RE.subn(TAILWIND_LOCAL, text)
    if n:
        html_file.write_text(new_text, encoding="utf-8")
        return True
    return False


def main() -> int:
    pages = list(ROOT.glob("*.html"))
    pages += list((ROOT / "blog").glob("*.html"))
    # Public pages kept at nested legacy WordPress paths.
    pages += list((ROOT / "locations").rglob("*.html"))
    pages += list((ROOT / "blog" / "wp_mapit_map").rglob("*.html"))
    admin_pages = list((ROOT / "admin").glob("*.html"))

    touched = 0
    for p in pages:
        changed, what = process(p)
        if changed:
            touched += 1
            print(f"  {p.relative_to(ROOT)}: {', '.join(what)}")

    admin_touched = 0
    for p in admin_pages:
        if process_tailwind_only(p):
            admin_touched += 1
            print(f"  {p.relative_to(ROOT)}: tailwind:1 (admin, no perf block)")

    print(
        f"==> optimize-pages: touched {touched} of {len(pages)} public + "
        f"{admin_touched} of {len(admin_pages)} admin files"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
