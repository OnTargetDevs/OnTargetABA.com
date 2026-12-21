"""
Bake the site footer into every page that uses assets/js/footer.js. Idempotent.

footer.js draws the footer in the browser from the inlined footer.json, so the
built HTML carried only an empty `<div id="site-footer" aria-busy="true"></div>`.
Crawlers that run no JS, link checkers and no-JS visitors saw no footer links,
and the legal pages linked only from the footer read as orphans. This script
renders the SAME markup from assets/data/footer.json at build time and
replaces the slot with it. footer.js finds no #site-footer slot and does
nothing; app.js still stamps [data-year].

The baked block sits between <!-- ota-footer-baked-start --> and
<!-- ota-footer-baked-end --> and is replaced on every run. Pages without the
slot (their own footer) are not touched, and the Google Ads landing pages and
thank-you pages (AD_PAGES_RE) are never touched, even when they carry the slot.

Keep render_* below in step with render() / renderColumn() in footer.js.

Run from anywhere:  python scripts/bake-footer.py
"""
from __future__ import annotations

import datetime
import json
import re
from pathlib import Path

ROOT = Path(__file__).parent.parent
START = "<!-- ota-footer-baked-start -->"
END = "<!-- ota-footer-baked-end -->"
SLOT_RE = re.compile(r'<div id="site-footer"(?: aria-busy="true")?></div>')
BAKED_RE = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)
USES_FOOTER_JS = 'src="/assets/js/footer.js'
# Paid-traffic landing pages and conversion pages stay byte-identical.
AD_PAGES_RE = re.compile(
    r"(^|/)(landing\.html|thank-you[^/]*|cleveland-aba-therapy|utah-aba-therapy|cleveland-autism-testing|aba-therapy-ut-pc[^/]*|[^/]*blanca-test[^/]*"
    r"|autism-testing-autism-evaluations-[^/]*|on-target-aba-autism-testing[^/]*|[^/]*-lp-g(-brand|-new)?)(/|$)"
)

PHONE_SVG = (
    '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">'
    '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92Z"/>'
    '</svg>'
)


def esc(s) -> str:
    """Same escaping as footer.js esc()."""
    return (
        ("" if s is None else str(s))
        .replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
    )


def render_location_link(link: dict) -> str:
    label = link.get("label") or ""
    parts = label.split(" | ")
    region = parts[0] if len(parts) > 1 else ""
    city = " | ".join(parts[1:]) if len(parts) > 1 else label
    return (
        '<li><a href="' + esc(link.get("href")) + '" class="hover:text-white">'
        + ('<span class="text-white font-semibold">' + esc(region) + "</span><br/>" if region else "")
        + esc(city)
        + "</a></li>"
    )


def render_column(col: dict, is_locations: bool) -> str:
    links = "".join(
        render_location_link(l) if is_locations
        else '<li><a href="' + esc(l.get("href")) + '" class="link-uline">' + esc(l.get("label")) + "</a></li>"
        for l in col.get("links") or []
    )
    ul_cls = "space-y-2.5 text-white/80 text-sm" if is_locations else "space-y-2.5 text-white/80"
    return (
        '<div class="lg:col-span-2">'
        '<div class="text-xs uppercase tracking-widest text-white/50 font-semibold mb-4">' + esc(col.get("title")) + "</div>"
        '<ul class="' + ul_cls + '">' + links + "</ul>"
        "</div>"
    )


def render_footer(data: dict, year: int) -> str:
    logo = data.get("logo") or {}
    phone = data.get("phone") or {}
    credit = data.get("credit") or {}
    cols = "".join(
        render_column(c, i == 3 or bool(re.search("location", str(c.get("title") or ""), re.I)))
        for i, c in enumerate(data.get("columns") or [])
    )
    legal = "".join(
        '<a href="' + esc(l.get("href")) + '" class="inline-block py-1 hover:text-white">' + esc(l.get("label")) + "</a>"
        for l in data.get("legalLinks") or []
    )
    copyright_text = re.sub(r"^©\s*", "", data.get("copyright") or "")
    return (
        '<footer class="bg-ink text-white">'
        '<div class="max-w-7xl mx-auto px-5 py-16 grid lg:grid-cols-12 gap-10">'
        '<div class="lg:col-span-4">'
        '<div class="flex items-center">'
        '<img src="' + esc(logo.get("src")) + '" alt="' + esc(logo.get("alt")) + '" width="734" height="120" class="h-10 w-auto" />'
        "</div>"
        '<p class="mt-4 text-white/70 max-w-sm">' + esc(data.get("tagline")) + "</p>"
        '<a href="' + esc(phone.get("href")) + '" class="mt-5 inline-flex items-center gap-2 font-semibold text-sun">'
        + PHONE_SVG + esc(phone.get("label"))
        + "</a>"
        '<nav aria-label="Legal" class="mt-6 flex flex-wrap gap-x-4 gap-y-1 text-xs text-white/60">' + legal + "</nav>"
        "</div>"
        + cols
        + "</div>"
        '<div class="border-t border-white/10">'
        '<div class="max-w-7xl mx-auto px-5 py-5 flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs text-white/55">'
        "<p>&copy;<span data-year>" + str(year) + "</span> " + esc(copyright_text) + "</p>"
        '<a href="' + esc(credit.get("url")) + '" target="_blank" rel="noopener" '
        'class="group inline-flex items-center gap-2 self-start md:self-auto px-3 py-1.5 rounded-full bg-white/5 hover:bg-white/10 border border-white/10 hover:border-white/20 text-white/65 hover:text-white transition-colors">'
        '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" class="h-3.5 w-3.5 text-[color:var(--c-coral)] group-hover:text-[color:var(--c-sun)] transition-colors">'
        '<path d="M12 2l2.39 7.36H22l-6.18 4.49 2.36 7.36L12 16.71l-6.18 4.5 2.36-7.36L2 9.36h7.61L12 2z"/>'
        "</svg>"
        '<span class="tracking-wide">Built by</span>'
        '<span class="relative font-display italic font-semibold text-white">'
        + esc(credit.get("name"))
        + '<span aria-hidden="true" class="pointer-events-none absolute inset-x-0 -bottom-0.5 h-px bg-gradient-to-r from-[color:var(--c-coral)] via-[color:var(--c-sun)] to-[color:var(--c-teal)] origin-left scale-x-0 group-hover:scale-x-100 transition-transform duration-300"></span>'
        "</span>"
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" class="h-3 w-3 transition-transform duration-300 group-hover:translate-x-0.5 group-hover:-translate-y-0.5" aria-hidden="true">'
        '<path d="M7 17L17 7M7 7h10v10"/>'
        "</svg>"
        "</a>"
        "</div>"
        "</div>"
        "</footer>"
    )


def bake(html_file: Path, footer_html: str) -> str:
    """Return 'baked', 'unchanged' or a skip reason."""
    if AD_PAGES_RE.search(html_file.relative_to(ROOT).as_posix()):
        return "skip: ad landing or thank-you page"
    text = html_file.read_bytes().decode("utf-8")
    if USES_FOOTER_JS not in text:
        return "skip: no footer.js"
    nl = "\r\n" if "\r\n" in text else "\n"
    block = START + nl + footer_html + nl + END
    m = BAKED_RE.search(text) or SLOT_RE.search(text)
    if not m:
        return "skip: no #site-footer slot"
    new = text[: m.start()] + block + text[m.end():]
    if new == text:
        return "unchanged"
    html_file.write_bytes(new.encode("utf-8"))
    return "baked"


def main() -> int:
    data = json.loads((ROOT / "assets/data/footer.json").read_text(encoding="utf-8"))
    footer_html = render_footer(data, datetime.date.today().year)
    pages = sorted(ROOT.glob("*.html")) + sorted((ROOT / "blog").glob("*.html"))
    pages += sorted(p for p in ROOT.glob("*/**/*.html") if p.parts[len(ROOT.parts)] not in ("admin", "blog", "node_modules"))
    pages += sorted((ROOT / "blog").glob("*/**/*.html"))
    counts: dict[str, int] = {}
    for p in pages:
        r = bake(p, footer_html)
        counts[r] = counts.get(r, 0) + 1
        if r == "baked":
            print(f"  {p.relative_to(ROOT).as_posix()}: baked")
    baked = counts.get("baked", 0) + counts.get("unchanged", 0)
    skipped = sum(v for k, v in counts.items() if k.startswith("skip"))
    print(f"==> bake-footer: {baked} pages carry the baked footer "
          f"({counts.get('baked', 0)} written, {counts.get('unchanged', 0)} unchanged); "
          f"{skipped} skipped (no footer.js, no #site-footer slot, or an ad/thank-you page)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
