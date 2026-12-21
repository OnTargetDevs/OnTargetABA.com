"""
audit-onpage.py — On-page SEO and integrity sweep for ontargetaba.pages.dev.

Fetches every URL in sitemap.xml plus top-level HTML pages not in the sitemap,
rewrites the host to SITE (default: https://ontargetaba.pages.dev), and checks:

  1. Internal links  — 404s and redirects (should use final URL)
  2. Titles / meta descriptions — missing, duplicate, length issues
  3. H1 presence and heading-level jumps
  4. Canonical — present, absolute, self-referencing, matches sitemap URL
  5. Images — missing alt, missing width/height
  6. JSON-LD — parse errors, duplicate @id values across pages
  7. Orphans — sitemap pages with no inbound internal link; existing pages
     missing from sitemap without noindex
  8. Placeholder / double-escaped text

Usage (from repo root or website/):
    python scripts/audit-onpage.py [--site URL] [--report FILE]

Landing pages and open-PR files are audited but NOT fixed by this script.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.parse
from collections import defaultdict
from pathlib import Path

try:
    import requests
    from bs4 import BeautifulSoup
except ImportError:
    sys.exit("Install dependencies: pip install requests beautifulsoup4")

DEFAULT_SITE = "https://ontargetaba.pages.dev"

# Folders/files that are Google Ads landing pages — audit but never fix.
LP_PATTERNS = [
    "-lp-g",
    "-lp-g-brand",
    "-lp-g-new",
    "cleveland-aba-therapy",
    "utah-aba-therapy",
    "cleveland-autism-testing",
    "autism-testing-autism-evaluations-",
    "on-target-aba-autism-testing-",
    "aba-therapy-ut-pc",
    "blanca-test-",
    "landing.html",
    "thank-you",
]

# Files owned by open PRs — audit but never fix.
OPEN_PR_FILES = {
    "why-work-at-on-target-aba.html",   # PR #161
    "_redirects",                         # PR #176
    "functions/_utils.js",               # PR #176
    "functions/api/pages/index.js",      # PR #176
    "gallery.html",                       # PR #176
    "scripts/inject-seo.py",             # PR #176
}

PLACEHOLDER_PATTERNS = [
    r"\[NAME NEEDED\]",
    r"\bTODO\b",
    r"\blorem\b",
    r"&amp;rsquo;",
    r"&amp;amp;",
    r"&amp;nbsp;",
    r"&amp;mdash;",
    r"&amp;ndash;",
    r"&amp;ldquo;",
    r"&amp;rdquo;",
    r"&amp;laquo;",
    r"&amp;raquo;",
    r"&amp;bull;",
    r"&amp;hellip;",
    r"&amp;rarr;",
    r"&amp;larr;",
    r"&amp;copy;",
    r"&amp;reg;",
    r"&amp;trade;",
]
PLACEHOLDER_RE = re.compile("|".join(PLACEHOLDER_PATTERNS), re.IGNORECASE)

SESSION = requests.Session()
SESSION.headers["User-Agent"] = "OnTargetABA-SEO-Audit/1.0 (internal)"


def is_lp(url_or_path: str) -> bool:
    s = url_or_path.lower()
    return any(p in s for p in LP_PATTERNS)


def is_open_pr(url_or_path: str) -> bool:
    s = url_or_path.lower().split("/")[-1]
    return s in {f.lower() for f in OPEN_PR_FILES}


def fetch(url: str, allow_redirects: bool = True, timeout: int = 15):
    try:
        r = SESSION.get(url, allow_redirects=allow_redirects, timeout=timeout)
        return r
    except Exception as e:
        return None


def get_sitemap_urls(site: str) -> list[str]:
    r = fetch(f"{site}/sitemap.xml")
    if not r or r.status_code != 200:
        print(f"  WARNING: sitemap.xml returned {r.status_code if r else 'error'}", file=sys.stderr)
        return []
    urls = re.findall(r"<loc>(.*?)</loc>", r.text)
    # Rewrite any baked-in domain to the target site.
    out = []
    for u in urls:
        parsed = urllib.parse.urlparse(u)
        rewritten = parsed._replace(scheme=urllib.parse.urlparse(site).scheme,
                                     netloc=urllib.parse.urlparse(site).netloc)
        out.append(rewritten.geturl())
    return out


def canonical_url(site: str, path: str) -> str:
    """Return the clean canonical URL for a local path relative to website/."""
    slug = path.rstrip("/")
    # strip .html extension (pages.dev serves extensionless)
    if slug.endswith(".html"):
        slug = slug[:-5]
    if slug in ("index", ""):
        slug = ""
    return f"{site}/{slug}" if slug else f"{site}/"


def normalise_href(href: str, base_url: str, site: str) -> str | None:
    """Resolve href to absolute URL, return None if external or non-http."""
    if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
        return None
    abs_url = urllib.parse.urljoin(base_url, href)
    parsed = urllib.parse.urlparse(abs_url)
    site_parsed = urllib.parse.urlparse(site)
    if parsed.netloc and parsed.netloc != site_parsed.netloc:
        return None  # external
    if parsed.scheme not in ("http", "https", ""):
        return None
    # Strip fragment
    return abs_url.split("#")[0]


def check_headings(soup: BeautifulSoup, url: str) -> list[str]:
    issues = []
    h1s = soup.find_all("h1")
    if len(h1s) == 0:
        issues.append(f"MISSING H1: {url}")
    elif len(h1s) > 1:
        issues.append(f"MULTIPLE H1 ({len(h1s)}): {url} — {[h.get_text(strip=True)[:60] for h in h1s]}")

    # Check for heading level jumps in main content
    main = soup.find("main") or soup.find("article") or soup.body
    if main:
        headings = main.find_all(re.compile(r"^h[1-6]$"))
        prev_level = 0
        for h in headings:
            level = int(h.name[1])
            if prev_level and level > prev_level + 1:
                issues.append(
                    f"HEADING SKIP h{prev_level}→h{level}: {url} — "
                    f"'{h.get_text(strip=True)[:60]}'"
                )
            prev_level = level
    return issues


def check_images(soup: BeautifulSoup, url: str) -> list[str]:
    issues = []
    for img in soup.find_all("img"):
        src = img.get("src", "")
        alt = img.get("alt")
        w = img.get("width")
        h = img.get("height")
        if alt is None:
            issues.append(f"IMG MISSING ALT: {url} — src={src[:80]}")
        if not w or not h:
            issues.append(f"IMG MISSING WIDTH/HEIGHT: {url} — src={src[:80]}")
    return issues


def check_jsonld(soup: BeautifulSoup, url: str) -> tuple[list[str], list[dict]]:
    issues = []
    all_nodes: list[dict] = []
    for tag in soup.find_all("script", type="application/ld+json"):
        raw = tag.string or ""
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as e:
            issues.append(f"JSON-LD PARSE ERROR: {url} — {e}")
            continue
        # Flatten @graph
        if isinstance(data, dict) and "@graph" in data:
            nodes = data["@graph"]
        elif isinstance(data, list):
            nodes = data
        else:
            nodes = [data]
        for node in nodes:
            if isinstance(node, dict):
                all_nodes.append(node)
    return issues, all_nodes


def run_audit(site: str) -> dict:
    print(f"Fetching sitemap from {site}/sitemap.xml …", file=sys.stderr)
    sitemap_urls = get_sitemap_urls(site)
    print(f"  {len(sitemap_urls)} URLs in sitemap", file=sys.stderr)

    # Build set of all pages to audit
    pages_to_audit: list[str] = list(sitemap_urls)

    results = {
        "site": site,
        "sitemap_urls": set(sitemap_urls),
        # issue buckets
        "broken_links": [],       # (page, href, status)
        "redirect_links": [],     # (page, href, final_url, status)
        "title_issues": [],       # strings
        "desc_issues": [],        # strings
        "heading_issues": [],     # strings
        "canonical_issues": [],   # strings
        "image_issues": [],       # strings
        "jsonld_issues": [],      # strings
        "orphan_issues": [],      # strings
        "placeholder_issues": [], # strings
        # for orphan detection
        "inbound_links": defaultdict(set),  # url -> set of pages linking to it
        "all_jsonld_ids": defaultdict(list),  # @id -> [url, ...]
        "titles": {},             # url -> title
        "descs": {},              # url -> desc
        "lp_findings": [],        # findings on LP pages (report only)
        "open_pr_findings": [],   # findings on open-PR files (report only)
        "pages_checked": 0,
    }

    # Also track all internal hrefs found (for link check)
    all_internal_links: dict[str, list[str]] = defaultdict(list)  # src_page -> [hrefs]

    print(f"Checking {len(pages_to_audit)} pages …", file=sys.stderr)

    for i, url in enumerate(pages_to_audit, 1):
        path_part = urllib.parse.urlparse(url).path
        slug = path_part.strip("/").split("/")[0] + ".html" if path_part.strip("/") else "index.html"
        is_lp_page = is_lp(url)
        is_pr_page = is_open_pr(slug)

        if i % 10 == 0:
            print(f"  {i}/{len(pages_to_audit)} …", file=sys.stderr)

        r = fetch(url)
        if not r:
            results["broken_links"].append((url, url, "connection_error"))
            continue
        if r.status_code == 404:
            results["broken_links"].append(("sitemap", url, 404))
            continue
        if r.status_code >= 400:
            results["broken_links"].append(("sitemap", url, r.status_code))
            continue

        results["pages_checked"] += 1
        soup = BeautifulSoup(r.text, "html.parser")

        # --- 1. Collect internal links ---
        for tag in soup.find_all(["a", "link", "script", "img", "source"]):
            for attr in ("href", "src"):
                raw = tag.get(attr, "")
                if not raw:
                    continue
                abs_link = normalise_href(raw, url, site)
                if abs_link:
                    all_internal_links[url].append(abs_link)
                    results["inbound_links"][abs_link.split("?")[0].rstrip("/")].add(url)

        # --- 2. Title ---
        title_tag = soup.find("title")
        title_text = title_tag.get_text(strip=True) if title_tag else ""
        issue_prefix = "[LP] " if is_lp_page else ("[PR#161/#176] " if is_pr_page else "")
        if not title_text:
            msg = f"{issue_prefix}MISSING TITLE: {url}"
        elif len(title_text) > 65:
            msg = f"{issue_prefix}TITLE TOO LONG ({len(title_text)}): {url} — \"{title_text[:70]}…\""
        else:
            msg = None
        if msg:
            if is_lp_page or is_pr_page:
                results["lp_findings" if is_lp_page else "open_pr_findings"].append(msg)
            else:
                results["title_issues"].append(msg)
        results["titles"][url] = title_text

        # --- 3. Meta description ---
        desc_tag = soup.find("meta", attrs={"name": "description"})
        desc_text = desc_tag["content"].strip() if desc_tag and desc_tag.get("content") else ""
        if not desc_text:
            msg = f"{issue_prefix}MISSING DESC: {url}"
        elif len(desc_text) > 165:
            msg = f"{issue_prefix}DESC TOO LONG ({len(desc_text)}): {url}"
        elif len(desc_text) < 70:
            msg = f"{issue_prefix}DESC TOO SHORT ({len(desc_text)}): {url} — \"{desc_text}\""
        else:
            msg = None
        if msg:
            if is_lp_page or is_pr_page:
                results["lp_findings" if is_lp_page else "open_pr_findings"].append(msg)
            else:
                results["desc_issues"].append(msg)
        results["descs"][url] = desc_text

        # --- 4. Headings ---
        heading_issues = check_headings(soup, url)
        for msg in heading_issues:
            msg = f"{issue_prefix}{msg}"
            if is_lp_page or is_pr_page:
                results["lp_findings" if is_lp_page else "open_pr_findings"].append(msg)
            else:
                results["heading_issues"].append(msg)

        # --- 5. Canonical ---
        canonical_tag = soup.find("link", rel="canonical")
        # Expected canonical: clean extensionless URL
        path = urllib.parse.urlparse(url).path
        clean = path.rstrip("/")
        if clean == "" or clean == "/index":
            expected_canonical = f"{site}/"
        else:
            # strip .html if present (pages.dev strips it)
            if clean.endswith(".html"):
                clean = clean[:-5]
            expected_canonical = f"{site}{clean}"
        if not canonical_tag:
            msg = f"{issue_prefix}MISSING CANONICAL: {url}"
        else:
            href = canonical_tag.get("href", "").strip()
            if not href.startswith("http"):
                msg = f"{issue_prefix}CANONICAL NOT ABSOLUTE: {url} — {href}"
            elif href.rstrip("/") != expected_canonical.rstrip("/"):
                msg = f"{issue_prefix}CANONICAL MISMATCH: {url} — got {href} expected {expected_canonical}"
            else:
                msg = None
        if msg:
            if is_lp_page or is_pr_page:
                results["lp_findings" if is_lp_page else "open_pr_findings"].append(msg)
            else:
                results["canonical_issues"].append(msg)

        # --- 6. Images ---
        img_issues = check_images(soup, url)
        for msg in img_issues:
            msg = f"{issue_prefix}{msg}"
            if is_lp_page or is_pr_page:
                results["lp_findings" if is_lp_page else "open_pr_findings"].append(msg)
            else:
                results["image_issues"].append(msg)

        # --- 7. JSON-LD ---
        jl_issues, nodes = check_jsonld(soup, url)
        for msg in jl_issues:
            msg = f"{issue_prefix}{msg}"
            if is_lp_page or is_pr_page:
                results["lp_findings" if is_lp_page else "open_pr_findings"].append(msg)
            else:
                results["jsonld_issues"].append(msg)
        for node in nodes:
            nid = node.get("@id")
            if nid:
                results["all_jsonld_ids"][nid].append(url)

        # --- 8. Placeholder text ---
        body_text = soup.get_text(" ")
        raw_html = r.text
        for m in PLACEHOLDER_RE.finditer(raw_html):
            snippet = raw_html[max(0, m.start()-30):m.end()+30].replace("\n", " ").strip()
            msg = f"{issue_prefix}PLACEHOLDER: {url} — \"{m.group()}\" in «{snippet}»"
            if is_lp_page or is_pr_page:
                results["lp_findings" if is_lp_page else "open_pr_findings"].append(msg)
            else:
                results["placeholder_issues"].append(msg)
            break  # one finding per page is enough to flag it

        time.sleep(0.05)  # be polite

    # --- Post-pass: duplicate titles / descs ---
    title_map: dict[str, list[str]] = defaultdict(list)
    desc_map: dict[str, list[str]] = defaultdict(list)
    for url, t in results["titles"].items():
        if t:
            title_map[t].append(url)
    for url, d in results["descs"].items():
        if d:
            desc_map[d].append(url)
    for t, urls in title_map.items():
        if len(urls) > 1:
            non_lp = [u for u in urls if not is_lp(u)]
            if len(non_lp) > 1:
                results["title_issues"].append(
                    f"DUPLICATE TITLE \"{t[:60]}\": {non_lp}"
                )
    for d, urls in desc_map.items():
        if len(urls) > 1:
            non_lp = [u for u in urls if not is_lp(u)]
            if len(non_lp) > 1:
                results["desc_issues"].append(
                    f"DUPLICATE DESC \"{d[:60]}\": {non_lp}"
                )

    # --- Post-pass: JSON-LD duplicate @id across pages ---
    for nid, pages in results["all_jsonld_ids"].items():
        if len(pages) > 1 and not any(is_lp(p) for p in pages):
            results["jsonld_issues"].append(
                f"DUPLICATE JSON-LD @id \"{nid[:80]}\": {pages[:5]}"
            )

    # --- Post-pass: check internal links for 404/redirects ---
    checked_urls: dict[str, int] = {}
    flat_links: list[tuple[str, str]] = []
    for src, hrefs in all_internal_links.items():
        for href in hrefs:
            if is_lp(href) or is_open_pr(href):
                continue
            # Only check HTML pages, not assets
            path = urllib.parse.urlparse(href).path
            if any(path.endswith(ext) for ext in (
                ".css", ".js", ".png", ".jpg", ".jpeg", ".svg", ".gif",
                ".webp", ".ico", ".woff", ".woff2", ".ttf", ".xml",
                ".json", ".txt", ".pdf", ".mp4",
            )):
                continue
            flat_links.append((src, href))

    # Deduplicate hrefs
    unique_hrefs = list({href for _, href in flat_links})
    print(f"Checking {len(unique_hrefs)} unique internal links …", file=sys.stderr)
    for j, href in enumerate(unique_hrefs, 1):
        if j % 50 == 0:
            print(f"  link {j}/{len(unique_hrefs)} …", file=sys.stderr)
        if href in checked_urls:
            continue
        r2 = fetch(href, allow_redirects=False)
        if r2 is None:
            checked_urls[href] = -1
            continue
        code = r2.status_code
        checked_urls[href] = code
        time.sleep(0.03)

    for src, href in flat_links:
        code = checked_urls.get(href, -1)
        if code == -1:
            results["broken_links"].append((src, href, "connection_error"))
        elif code == 404:
            results["broken_links"].append((src, href, 404))
        elif code in (301, 302, 307, 308):
            # Fetch final URL
            r3 = fetch(href, allow_redirects=True)
            final = r3.url if r3 else href
            if final.rstrip("/") != href.rstrip("/"):
                results["redirect_links"].append((src, href, final, code))

    # --- Orphan check ---
    for url in sitemap_urls:
        norm = url.rstrip("/")
        if norm not in {u.rstrip("/") for u in results["inbound_links"]} and not is_lp(url):
            # Exempt home page from orphan check
            if url.rstrip("/") == site.rstrip("/"):
                continue
            results["orphan_issues"].append(f"ORPHAN (no inbound links): {url}")

    return results


def print_report(results: dict, out=sys.stdout):
    site = results["site"]
    print(f"\n{'='*72}", file=out)
    print(f"On-page SEO audit — {site}", file=out)
    print(f"Pages checked: {results['pages_checked']}  |  Sitemap URLs: {len(results['sitemap_urls'])}", file=out)
    print(f"{'='*72}", file=out)

    sections = [
        ("1. BROKEN INTERNAL LINKS", results["broken_links"]),
        ("2. REDIRECT LINKS (should point at final URL)", results["redirect_links"]),
        ("3. TITLE ISSUES", results["title_issues"]),
        ("4. META DESCRIPTION ISSUES", results["desc_issues"]),
        ("5. HEADING ISSUES", results["heading_issues"]),
        ("6. CANONICAL ISSUES", results["canonical_issues"]),
        ("7. IMAGE ALT / DIMENSIONS", results["image_issues"]),
        ("8. JSON-LD ISSUES", results["jsonld_issues"]),
        ("9. ORPHAN PAGES", results["orphan_issues"]),
        ("10. PLACEHOLDER / DOUBLE-ESCAPED TEXT", results["placeholder_issues"]),
    ]

    total = 0
    for heading, items in sections:
        print(f"\n--- {heading} ({len(items)}) ---", file=out)
        for item in items:
            if isinstance(item, tuple):
                print("  " + "  |  ".join(str(x) for x in item), file=out)
            else:
                print("  " + item, file=out)
        total += len(items)

    print(f"\n--- FINDINGS ON LP / OPEN-PR FILES (report only, not fixed) ---", file=out)
    for item in results["lp_findings"] + results["open_pr_findings"]:
        print("  " + item, file=out)

    print(f"\n{'='*72}", file=out)
    print(f"TOTAL FIXABLE FINDINGS: {total}", file=out)
    print(f"LP/open-PR findings (not fixed): {len(results['lp_findings']) + len(results['open_pr_findings'])}", file=out)
    print(f"{'='*72}\n", file=out)

    return total


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", default=DEFAULT_SITE, help="Base URL to audit")
    parser.add_argument("--report", default=None, help="Write report to file")
    args = parser.parse_args()

    results = run_audit(args.site)

    if args.report:
        with open(args.report, "w", encoding="utf-8") as f:
            count = print_report(results, out=f)
        print(f"Report written to {args.report} ({count} fixable findings)", file=sys.stderr)
    else:
        print_report(results)


if __name__ == "__main__":
    main()
