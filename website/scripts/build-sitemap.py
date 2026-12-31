"""Build sitemap.xml + robots.txt for the On Target ABA site.

Reads assets/blog/index.json for blog post slugs + dates, combines with
the static-page registry below, and emits website/sitemap.xml.
Idempotent — re-run any time pages are added or blog content is updated.

URLs use the production canonical domain and the cleanUrls form (no
trailing .html) so they match vercel.json's `cleanUrls: true` setting
and the SEO injection's canonical links.
"""
from __future__ import annotations
import datetime as _dt
import json
import os
import re
import subprocess
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).parent.parent
# Mirror inject-seo.py: SITE_DOMAIN env var (set on CF Pages to the
# current deploy host) overrides the legacy ontargetaba.com default
# so the sitemap reflects beta.ontargetaba.com until production
# cuts over from the WP install.
SITE = (os.environ.get("SITE_DOMAIN") or "https://ontargetaba.com").rstrip("/")
SITEMAP_PATH = ROOT / "sitemap.xml"
ROBOTS_PATH = ROOT / "robots.txt"
INDEX_JSON = ROOT / "assets" / "blog" / "index.json"
REDIRECTS_PATH = ROOT / "_redirects"
REDIRECT_STATUSES = {"301", "302", "308"}

# (path, priority, changefreq) — paths are URLs without the .html
# Thank-you confirmations are intentionally skipped (noindex'd in
# scripts/inject-seo.py).
STATIC_PAGES = [
    ("/",                                 "1.0", "weekly"),
    ("/autism-testing",                   "0.95", "weekly"),
    ("/our-services",                     "0.9",  "weekly"),
    ("/center-based-aba-therapy",         "0.85", "monthly"),
    ("/in-home-aba-therapy",              "0.85", "monthly"),
    ("/early-intervention-autism-program","0.85", "monthly"),
    ("/murray-utah",                      "0.85", "weekly"),
    ("/mayfield-ohio",                    "0.85", "weekly"),
    ("/brooklyn-ohio",                    "0.85", "weekly"),
    ("/gahanna-ohio",                     "0.85", "weekly"),
    ("/reynoldsburg-ohio",                "0.85", "weekly"),
    ("/locations",                        "0.8",  "monthly"),
    ("/about",                            "0.75", "monthly"),
    ("/our-process",                      "0.7",  "monthly"),
    ("/insurance",                        "0.85", "monthly"),
    ("/faqs",                             "0.8",  "monthly"),
    ("/contact",                          "0.85", "monthly"),
    ("/pre-intake-form",                  "0.8",  "monthly"),
    ("/aba-therapy-guide",                "0.7",  "monthly"),
    ("/aba-glossary",                     "0.65", "monthly"),
    ("/careers",                          "0.7",  "monthly"),
    ("/become-an-rbt",                    "0.65", "monthly"),
    ("/rbt-jobs",                         "0.65", "monthly"),
    ("/bcba-jobs",                        "0.65", "monthly"),
    ("/bcba-jobs-ohio",                   "0.65", "monthly"),
    ("/bcba-jobs-utah",                   "0.65", "monthly"),
    ("/why-work-at-on-target-aba",        "0.6",  "monthly"),
    ("/clinical-philosophy",              "0.65", "monthly"),
    ("/meet-the-team",                    "0.7",  "monthly"),
    ("/gallery",                          "0.6",  "monthly"),
    ("/job-application",                  "0.5",  "yearly"),
    ("/employment-application",           "0.5",  "yearly"),
    ("/blog",                             "0.9",  "daily"),
    ("/privacy-policy",                   "0.3",  "yearly"),
    ("/terms-of-service",                 "0.3",  "yearly"),
    ("/cookie-consent",                   "0.3",  "yearly"),
    ("/disclaimer",                       "0.3",  "yearly"),
    ("/icon-attribution",                 "0.2",  "yearly"),
    ("/notice-of-privacy-practices",      "0.3",  "yearly"),
    ("/nondiscrimination-notice",         "0.3",  "yearly"),
    ("/school-based-aba-therapy",         "0.85", "monthly"),
    ("/locations/aba-therapy-in-ohio/",   "0.8",  "monthly"),
    ("/blog/wp_mapit_map/ohio-map/",      "0.5",  "monthly"),
    ("/blog/wp_mapit_map/utah-map/",      "0.5",  "monthly"),
    ("/salt-lake-city", "0.85", "monthly"),
    ("/cleveland", "0.85", "monthly"),
    ("/columbus", "0.85", "monthly"),
    ("/insurance-aetna", "0.75", "monthly"),
    ("/insurance-anthem", "0.75", "monthly"),
    ("/insurance-united-healthcare", "0.75", "monthly"),
    ("/insurance-medicaid-utah", "0.8", "monthly"),
    ("/insurance-medicaid-ohio", "0.8", "monthly"),
    ("/autism-scholarship-program-ohio", "0.7", "monthly"),
    ("/signs-of-autism-in-toddlers", "0.7", "monthly"),
    ("/signs-of-autism-in-girls", "0.7", "monthly"),
    ("/late-autism-diagnosis", "0.65", "monthly"),
    ("/aba-vs-speech-therapy", "0.7", "monthly"),
    ("/aba-vs-occupational-therapy", "0.7", "monthly"),
    ("/cost-of-autism-evaluation", "0.7", "monthly"),
    ("/how-long-does-aba-therapy-take", "0.7", "monthly"),
    ("/aba-for-toddlers", "0.8", "monthly"),
    ("/aba-for-preschoolers", "0.8", "monthly"),
    ("/aba-for-school-age", "0.8", "monthly"),
    ("/aba-for-teenagers", "0.75", "monthly"),
    ("/aba-for-nonverbal-children", "0.75", "monthly"),
]

# noindex'd pages — omit from sitemap entirely. Any page whose built HTML
# carries a robots noindex meta is also skipped (see is_noindex), so a page
# marked noindex in inject-seo.py never needs a second entry here. Google Ads
# landing pages are not listed at all.
SKIP = {"/thank-you", "/thank-you-confirmation"}
NOINDEX_RE = re.compile(r"<meta[^>]+name=[\"']robots[\"'][^>]*noindex", re.I)


def today_iso() -> str:
    return _dt.date.today().isoformat()


def load_i18n() -> tuple[set[str], list[dict]]:
    """(English paths that have translations, the languages that have a words file)."""
    d = ROOT / "scripts" / "i18n"
    try:
        cfg = json.loads((d / "languages.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        return set(), []
    paths = {"/" if p == "index" else "/" + p for p in cfg["pages"]}
    return paths, [l for l in cfg["languages"] if not l.get("hold")]


def url_node(loc: str, lastmod: str | None, changefreq: str, priority: str, alternates: str = "") -> str:
    return (
        "  <url>\n"
        f"    <loc>{escape(loc)}</loc>\n"
        f"{alternates}"
        + (f"    <lastmod>{lastmod}</lastmod>\n" if lastmod else "")
        + f"    <changefreq>{changefreq}</changefreq>\n"
        f"    <priority>{priority}</priority>\n"
        "  </url>\n"
    )


def page_file(path: str) -> Path | None:
    """The HTML file a clean URL is served from, or None if there is none."""
    rel = norm_path(path).lstrip("/")
    if not rel:
        return ROOT / "index.html"
    for cand in (ROOT / f"{rel}.html", ROOT / rel / "index.html"):
        if cand.is_file():
            return cand
    return None


def is_noindex(page: Path) -> bool:
    return bool(NOINDEX_RE.search(page.read_text(encoding="utf-8", errors="ignore")))


def _git_has_history() -> bool:
    """False on a shallow clone (Cloudflare Pages builds), where every file's
    last commit is the branch head and the date would be the build day."""
    try:
        out = subprocess.run(["git", "rev-parse", "--is-shallow-repository"],
                             cwd=ROOT, capture_output=True, text=True, timeout=20)
        return out.returncode == 0 and out.stdout.strip() == "false"
    except Exception:
        return False


GIT_HAS_HISTORY = _git_has_history()


def git_lastmod(page: Path) -> str | None:
    """Last commit date of the page's file; None (lastmod omitted) without full git history."""
    if not GIT_HAS_HISTORY:
        return None
    try:
        out = subprocess.run(["git", "log", "-1", "--format=%cs", "--", str(page)],
                             cwd=ROOT, capture_output=True, text=True, timeout=20)
        d = out.stdout.strip()
        return d if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d) else None
    except Exception:
        return None


def norm_path(path: str) -> str:
    return path.rstrip("/") or "/"


def load_redirect_sources() -> set[str]:
    """Source paths _redirects sends elsewhere; the sitemap must not list them."""
    if not REDIRECTS_PATH.exists():
        return set()
    sources: set[str] = set()
    for line in REDIRECTS_PATH.read_text(encoding="utf-8-sig").splitlines():
        fields = line.split()
        if len(fields) < 3 or fields[0].startswith("#"):
            continue
        if fields[2] in REDIRECT_STATUSES:
            sources.add(norm_path(fields[0]))
    return sources


def load_blog_posts() -> list[dict]:
    if not INDEX_JSON.exists():
        print(f"  ! {INDEX_JSON.relative_to(ROOT)} missing; "
              f"run build-blog-index.py first")
        return []
    try:
        data = json.loads(INDEX_JSON.read_text(encoding="utf-8"))
        return data.get("posts", []) or []
    except Exception as e:
        print(f"  ! failed to parse index.json: {e}")
        return []


def main() -> int:
    today = today_iso()
    redirected = load_redirect_sources()

    parts: list[str] = []
    parts.append('<?xml version="1.0" encoding="UTF-8"?>\n')
    parts.append('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n')

    # Static pages
    static_count = 0
    i18n_count = 0
    i18n_paths, i18n_langs = load_i18n()
    for path, priority, changefreq in STATIC_PAGES:
        if path in SKIP:
            continue
        if norm_path(path) in redirected:
            print(f"  - skipped (redirect source): {path}")
            continue
        page = page_file(path)
        if page is None:
            print(f"  - skipped (no page file): {path}")
            continue
        if is_noindex(page):
            print(f"  - skipped (noindex): {path}")
            continue
        lastmod = git_lastmod(page)
        loc = SITE if path == "/" else SITE + path
        if path in i18n_paths and i18n_langs:
            urls = [("en", loc)] + [(l["tag"], f"{SITE}/{l['code']}{path}") for l in i18n_langs]
            alts = "".join(f'    <xhtml:link rel="alternate" hreflang="{t}" href="{escape(u)}"/>\n'
                           for t, u in urls + [("x-default", loc)])
            for t, u in urls:
                parts.append(url_node(u, lastmod, changefreq, priority if t == "en" else "0.6", alts))
            static_count += 1
            i18n_count += len(urls) - 1
            continue
        parts.append(url_node(loc, lastmod, changefreq, priority))
        static_count += 1

    # Blog posts
    posts = load_blog_posts()
    post_count = 0
    for p in posts:
        slug = (p.get("slug") or "").strip()
        if not slug:
            continue
        if norm_path(f"/blog/posts/{slug}") in redirected:
            print(f"  - skipped (redirect source): /blog/posts/{slug}")
            continue
        lastmod = (p.get("date") or today).strip() or today
        loc = f"{SITE}/blog/posts/{slug}"
        parts.append(url_node(loc, lastmod, "monthly", "0.6"))
        post_count += 1

    parts.append("</urlset>\n")

    SITEMAP_PATH.write_text("".join(parts), encoding="utf-8")
    print(f"  + sitemap.xml: {static_count} static + {i18n_count} translated + {post_count} blog "
          f"= {static_count + i18n_count + post_count} URLs")

    robots = (
        "# On Target ABA\n"
        "User-agent: *\n"
        "Allow: /\n"
        "Disallow: /test.html\n"
        "\n"
        "# Bots that misbehave can be blocked individually here.\n"
        "\n"
        f"Sitemap: {SITE}/sitemap.xml\n"
    )
    ROBOTS_PATH.write_text(robots, encoding="utf-8")
    print(f"  + robots.txt")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
