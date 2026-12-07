"""
Bake the site header into every page that uses assets/js/header.js. Idempotent.

header.js used to build the announcement bar, sticky nav, mobile panel and
breadcrumb in the browser after a deferred script ran, so the header logo
(the home page's largest paint) appeared seconds late. This script renders
the SAME markup from assets/data/header.json at build time, per page (active
nav link and breadcrumb computed exactly as header.js computes them), and
replaces the page's `<div id="site-header"></div>` with it. header.js sees
`header[data-ota-baked]` and only wires behaviour.

The baked block sits between <!-- ota-header-baked-start --> and
<!-- ota-header-baked-end --> and is replaced on every run. inject-seo.py
anchors its static breadcrumb after the first </header>, which lands inside
the baked block; this script moves that block back out, after the end marker.

Keep render_* below in step with the matching functions in header.js.

Run from anywhere:  python scripts/bake-header.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).parent.parent
START = "<!-- ota-header-baked-start -->"
END = "<!-- ota-header-baked-end -->"
SLOT = '<div id="site-header"></div>'
BAKED_RE = re.compile(re.escape(START) + r"(.*?)" + re.escape(END), re.S)
CRUMB_BLOCK_RE = re.compile(r"<!-- auto-crumb-start -->.*?<!-- auto-crumb-end -->(?:\r?\n)?", re.S)
STATIC_CRUMB_RE = re.compile(r"<nav\b[^>]*\bdata-static-breadcrumb\b")
# CLS reserve for the empty #site-header slot; dead once the header is baked.
CLS_RESERVE_RE = re.compile(r'[ \t]*<style id="ota-cls-reserve">.*?</style>(?:\r?\n)?', re.S)
USES_HEADER_JS = 'src="/assets/js/header.js'

SEP = '<svg class="w-3 h-3 text-mute shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M9 5l7 7-7 7"/></svg>'
PHONE_SVG = (
    '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">'
    '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92Z"/>'
    '</svg>'
)


def esc(s) -> str:
    """Same escaping as header.js esc()."""
    return (
        ("" if s is None else str(s))
        .replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
    )


def page_slug(html_file: Path) -> str:
    """URL slug header.js's pageSlug() sees for this file (CF Pages strips .html)."""
    p = "/" + html_file.relative_to(ROOT).as_posix()
    if p == "/index.html":
        return "/"
    if p.endswith("/index.html"):
        p = p[: -len("/index.html")]
    elif p.endswith(".html"):
        p = p[: -len(".html")]
    return p


def get_crumbs(data: dict, slug: str):
    m = data.get("breadcrumbs") or {}
    if slug.startswith("/blog/posts/"):
        return m.get("/blog/post")
    return m.get(slug)


def get_active_section(data: dict, slug: str) -> str:
    mapped = (data.get("activeSectionMap") or {}).get(slug)
    if mapped:
        return mapped
    if slug.startswith("/blog/"):
        return "Blog"
    return ""


def render_crumbs(data: dict, slug: str, has_static: bool) -> str:
    if has_static:
        return ""
    crumbs = get_crumbs(data, slug)
    if not crumbs or len(crumbs) < 2:
        return ""
    parts = []
    for i, entry in enumerate(crumbs):
        label, href = entry[0], entry[1] if len(entry) > 1 else None
        if i == len(crumbs) - 1 or not href:
            parts.append('<span class="text-ink font-semibold" aria-current="page">' + esc(label) + "</span>")
        else:
            parts.append('<a href="' + esc(href) + '" class="inline-block py-3 -my-3 hover:text-coral transition">' + esc(label) + "</a>")
    return (
        '<nav aria-label="Breadcrumb" class="bg-cream/60 border-b border-line">'
        '<div class="max-w-7xl mx-auto px-5 py-3 text-sm text-mute flex items-center gap-2 flex-wrap">'
        + SEP.join(parts)
        + "</div></nav>"
    )


ICONS = {
    "services": '<path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/>',
    "insurance": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10Z"/><path d="m9 12 2 2 4-4"/>',
    "locations": '<path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/>',
    "about": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    "blog": '<path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2Z"/><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7Z"/>',
}
CHEV = '<svg class="ota-chev" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>'


def icon_svg(name) -> str:
    if name not in ICONS:
        return ""
    return ('<svg class="ota-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" '
            'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + ICONS[name] + "</svg>")


def id_for(label) -> str:
    return re.sub(r"[^a-z0-9]+", "-", str(label or "").lower()).strip("-")


def href_to_path(href) -> str:
    """Same as header.js hrefToPath()."""
    if not href:
        return ""
    p = href
    if p.endswith("/index.html"):
        p = p[: -len("/index.html")]
    elif p.endswith(".html"):
        p = p[: -len(".html")]
    return p or "/"


def build_nav(data: dict) -> list:
    """Same as header.js buildNav(): navGroups, plus any navLinks entry no menu covers."""
    groups = data.get("navGroups") if isinstance(data.get("navGroups"), list) else []
    flat = data.get("navLinks") or []
    plain = lambda l: {"label": l.get("label"), "href": l.get("href"), "section": l.get("section")}
    if not groups:
        return [plain(l) for l in flat]
    covered = set()
    for g in groups:
        if g.get("href"):
            covered.add(href_to_path(g["href"]))
        for it in g.get("items") or []:
            if it.get("href"):
                covered.add(href_to_path(it["href"]))
    return groups + [plain(l) for l in flat if l.get("href") and href_to_path(l["href"]) not in covered]


def group_active(e: dict, active: str, slug: str) -> bool:
    return bool(active and active in (e.get("sections") or [])) or any(
        it.get("href") and href_to_path(it["href"]) == slug for it in e.get("items") or [])


def plain_active(e: dict, active: str) -> bool:
    return bool(active) and (e.get("section") == active or e.get("label") == active)


def items_html(items: list, slug: str, cls: str) -> str:
    out = []
    for it in items:
        if it.get("heading"):
            out.append('<li class="ota-dd-head">' + esc(it["heading"]) + "</li>")
            continue
        cur = ' aria-current="page"' if href_to_path(it.get("href")) == slug else ""
        out.append('<li><a data-nav-link href="' + esc(it.get("href")) + '" class="' + cls + '"' + cur + ">"
                   + esc(it.get("label")) + "</a></li>")
    return "".join(out)


def desktop_nav_html(nav: list, active: str, slug: str) -> str:
    out = []
    for e in nav:
        if isinstance(e.get("items"), list):
            i = "ota-dd-" + id_for(e.get("label"))
            act = " is-active" if group_active(e, active, slug) else ""
            out.append(
                '<li class="ota-dd" data-dd>'
                '<button type="button" class="ota-nav-item' + act + '" data-dd-toggle aria-expanded="false" aria-controls="' + i + '">'
                + icon_svg(e.get("icon")) + "<span>" + esc(e.get("label")) + "</span>" + CHEV
                + "</button>"
                '<div class="ota-dd-menu" id="' + i + '" data-dd-menu><ul>' + items_html(e["items"], slug, "ota-dd-link") + "</ul></div>"
                "</li>")
        else:
            act = plain_active(e, active)
            out.append(
                '<li><a data-nav-link href="' + esc(e.get("href")) + '" class="ota-nav-item' + (" is-active" if act else "") + '"'
                + (' aria-current="page"' if act else "") + ">" + icon_svg(e.get("icon")) + "<span>" + esc(e.get("label")) + "</span></a></li>")
    return '<ul class="ota-nav-list">' + "".join(out) + "</ul>"


def mobile_nav_html(nav: list, active: str, slug: str) -> str:
    out = []
    for e in nav:
        if isinstance(e.get("items"), list):
            on = group_active(e, active, slug)
            out.append(
                '<details class="ota-mgrp"' + (" open" if on else "") + ">"
                '<summary class="ota-mrow' + (" is-active" if on else "") + '">' + icon_svg(e.get("icon"))
                + "<span>" + esc(e.get("label")) + "</span>" + CHEV + "</summary>"
                '<ul class="ota-msub">' + items_html(e["items"], slug, "ota-mlink") + "</ul>"
                "</details>")
        else:
            act = plain_active(e, active)
            out.append(
                '<a data-nav-link href="' + esc(e.get("href")) + '" class="ota-mrow' + (" is-active" if act else "") + '"'
                + (' aria-current="page"' if act else "") + ">" + icon_svg(e.get("icon")) + "<span>" + esc(e.get("label")) + "</span></a>")
    return "".join(out)


def header_css() -> str:
    """assets/css/header.css, comments stripped and whitespace collapsed, for inlining."""
    css = (ROOT / "assets/css/header.css").read_text(encoding="utf-8")
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    css = re.sub(r"\s+", " ", css)
    css = re.sub(r"\s*([{};])\s*", r"\1", css)
    return '<style id="ota-hdr-css">' + css.strip() + "</style>"


def render_announcement(a) -> str:
    if not a or not a.get("text"):
        return ""
    link = ""
    if a.get("linkHref") and a.get("linkLabel"):
        link = (' <a href="' + esc(a["linkHref"]) + '" class="underline underline-offset-2 hover:text-sun">'
                + esc(a["linkLabel"]) + "</a>")
    return (
        '<div class="bg-ink text-white text-sm">'
        '<div class="max-w-7xl mx-auto px-5 py-2.5 flex flex-wrap items-center justify-center gap-x-6 gap-y-1">'
        '<span class="inline-flex items-center gap-2">'
        '<span class="relative flex h-2 w-2">'
        '<span class="absolute inline-flex h-full w-full rounded-full bg-coral opacity-75 animate-ping"></span>'
        '<span class="relative inline-flex rounded-full h-2 w-2 bg-coral"></span>'
        "</span>"
        '<span class="font-semibold tracking-wide">' + esc(a["text"]) + "</span>"
        + link
        + "</span></div></div>"
    )


def render_header(data: dict, slug: str) -> str:
    active = get_active_section(data, slug)
    nav = build_nav(data)
    logo = data.get("logo") or {}
    cta = data.get("cta") or {}
    phone = cta.get("phone") or {}
    primary = cta.get("primary") or {}
    return (
        '<header class="nav-bar sticky top-0 z-40 border-b border-transparent transition" data-ota-baked>'
        '<div class="ota-hdr-row mx-auto py-3.5 flex items-center justify-between">'
        '<a href="' + esc(logo.get("href") or "/") + '" class="ota-logo-link flex items-center group" aria-label="'
        + esc(logo.get("alt") or "On Target ABA") + ' &mdash; home">'
        '<img src="' + esc(logo.get("src")) + '" alt="' + esc(logo.get("alt")) + '" width="734" height="120" fetchpriority="high"'
        ' class="ota-logo transition-transform group-hover:scale-[1.02]" />'
        "</a>"
        '<nav class="ota-hdr-nav hidden lg:flex items-center" aria-label="Primary">'
        + desktop_nav_html(nav, active, slug)
        + "</nav>"
        '<div class="ota-hdr-cta hidden lg:flex items-center gap-2">'
        '<a href="' + esc(phone.get("href")) + '" class="btn btn-ghost text-sm">' + PHONE_SVG + " " + esc(phone.get("label")) + "</a>"
        '<a href="' + esc(primary.get("href")) + '" class="btn btn-coral text-sm">' + esc(primary.get("label")) + "</a>"
        "</div>"
        '<button class="lg:hidden inline-grid place-items-center w-11 h-11 rounded-full bg-white shadow ring-1 ring-line" data-mnav-toggle aria-expanded="false" aria-label="Menu" style="margin-right: env(safe-area-inset-right, 0px);">'
        '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#08424C" stroke-width="2.2"><path d="M3 6h18M3 12h18M3 18h18"/></svg>'
        "</button>"
        "</div>"
        '<div class="mnav lg:hidden absolute top-full left-0 right-0 bg-white border-y border-line shadow-lg" data-mnav-panel>'
        '<nav class="px-5 py-3 grid" aria-label="Menu">'
        + mobile_nav_html(nav, active, slug)
        + '<div class="grid grid-cols-2 gap-2 mt-3">'
        '<a href="' + esc(phone.get("href")) + '" class="btn btn-ghost justify-center text-sm">Call</a>'
        '<a href="' + esc(primary.get("href")) + '" class="btn btn-coral justify-center text-sm">' + esc(primary.get("label")) + "</a>"
        "</div></nav></div>"
        "</header>"
    )


def bake(html_file: Path, data: dict) -> str:
    """Return 'baked', 'unchanged' or a skip reason."""
    text = html_file.read_bytes().decode("utf-8")
    if USES_HEADER_JS not in text:
        return "skip: no header.js"
    m = BAKED_RE.search(text)
    if m:
        before, after = text[: m.start()], text[m.end():]
        moved = "".join(CRUMB_BLOCK_RE.findall(m.group(1)))
    elif SLOT in text:
        before, after = text.split(SLOT, 1)
        moved = ""
    else:
        return "skip: no #site-header slot"
    has_static = bool(STATIC_CRUMB_RE.search(before + moved + after))
    slug = page_slug(html_file)
    crumbs = render_crumbs(data, slug, has_static)
    nl = "\r\n" if "\r\n" in text else "\n"
    block = (
        START + nl
        + header_css() + nl
        + render_announcement(data.get("announcementBar")) + nl
        + render_header(data, slug) + nl
        + (crumbs + nl if crumbs else "")
        + END
    )
    if moved:
        block += nl + moved.rstrip("\r\n") + ("" if after.startswith(("\n", "\r\n")) else nl)
    new = CLS_RESERVE_RE.sub("", before + block + after)
    if new == text:
        return "unchanged"
    html_file.write_bytes(new.encode("utf-8"))
    return "baked"


def main() -> int:
    data = json.loads((ROOT / "assets/data/header.json").read_text(encoding="utf-8"))
    pages = sorted(ROOT.glob("*.html")) + sorted((ROOT / "blog").glob("*.html"))
    pages += sorted(p for p in ROOT.glob("*/**/*.html") if p.parts[len(ROOT.parts)] not in ("admin", "blog", "node_modules"))
    # Legacy WordPress paths nested under /blog/ (e.g. /blog/wp_mapit_map/ohio-map/).
    pages += sorted((ROOT / "blog").glob("*/**/*.html"))
    counts: dict[str, int] = {}
    for p in pages:
        r = bake(p, data)
        counts[r] = counts.get(r, 0) + 1
        if r == "baked":
            print(f"  {p.relative_to(ROOT).as_posix()}: baked")
    baked = counts.get("baked", 0) + counts.get("unchanged", 0)
    print(f"==> bake-header: {baked} pages carry the baked header "
          f"({counts.get('baked', 0)} written, {counts.get('unchanged', 0)} unchanged); "
          f"{sum(v for k, v in counts.items() if k.startswith('skip'))} skipped (no header.js)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
