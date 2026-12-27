#!/usr/bin/env python3
"""Generate page URL list for Lighthouse CI audits.

Scans website/ for *.html (excluding non-pages) and also generates /blog/posts/<slug>
URLs from website/assets/blog/*.md (client-side-rendered posts). Outputs
newline-separated URLs for a given base URL. Supports sharding for parallel
matrix jobs.

Usage:
    # All pages for production
    python3 list-pages.py --base-url https://beta.ontargetaba.com

    # Shard 2 of 12 for a matrix job
    python3 list-pages.py --base-url https://... --shard 2 --total 12

    # Map changed files (from git diff) to URL paths: changed pages and posts, pages that
    # show a changed picture, and SAMPLE_PAGES when code shared by every page changed
    python3 list-pages.py --changed-files /tmp/changed.txt --base-url https://...

    python3 list-pages.py --self-test

    # Just print the count
    python3 list-pages.py --count
"""
import argparse, pathlib, re, sys

EXCLUDE_NAMES = {"404.html", "test.html", "landing.html"}
EXCLUDE_TOP_DIRS = {"admin", "functions", "assets", "node_modules"}
EXCLUDE_PATHS = {"blog/post.html"}

# Code and data that every page is built from. A change here is measured on one page of each kind.
SHARED = re.compile(r"^website/(assets/(js|css|fonts|templates|vendor)/|assets/(asset-manifest|blog/index|data/(header|footer|widget|head-scripts|pages|blog-settings))\.json$|blog/post\.html$"
                    r"|_headers$|_redirects$|_routes\.json$|tailwind\.config\.js$|build\.sh$|package\.json$|scripts/(?!i18n/|test-)[^/]+$)")
SAMPLE_PAGES = ["/", "/center-based-aba-therapy", "/cleveland", "/insurance", "/autism-testing", "/contact", "/blog",
                "/cleveland-aba-therapy", "/blog/posts/what-to-expect-starting-aba-therapy"]
IMAGE = re.compile(r"^website/(.+\.(?:webp|png|jpe?g|svg|avif|gif))$", re.I)


def collect_blog_posts(website: pathlib.Path) -> list[str]:
    """Return sorted /blog/posts/<slug> URL paths from website/assets/blog/*.md."""
    blog_dir = website / "assets" / "blog"
    if not blog_dir.is_dir():
        return []
    return sorted(
        "/blog/posts/" + md.stem
        for md in blog_dir.glob("*.md")
    )


def collect_pages(website: pathlib.Path) -> list[str]:
    """Return sorted URL paths for all auditable pages under website/."""
    paths: set[str] = set()
    for html in website.rglob("*.html"):
        rel = html.relative_to(website)
        parts = rel.parts
        if parts[0] in EXCLUDE_TOP_DIRS:
            continue
        if html.name in EXCLUDE_NAMES:
            continue
        rel_posix = "/".join(parts)
        if rel_posix in EXCLUDE_PATHS:
            continue
        if html.name == "index.html":
            if len(parts) == 1:
                paths.add("/")
            elif len(parts) == 2:
                paths.add("/" + parts[0])
            # Deeper nested index.html (e.g. functions/) already excluded above
        elif len(parts) == 1:
            paths.add("/" + html.stem)
        # Pages more than 1 level deep with non-index names are sub-templates; skip
    html_pages = sorted(paths, key=lambda p: ("" if p == "/" else p.lstrip("/")))
    blog_pages = collect_blog_posts(website)
    return html_pages + blog_pages


def with_touched_pages(lines: list[str], website: pathlib.Path) -> list[str]:
    """Add the page and post files that name a changed picture."""
    names = {pathlib.PurePosixPath(m[1]).name for m in map(IMAGE.match, lines) if m}
    if not names:
        return lines
    sources = [*website.rglob("*.html"), *(website / "assets" / "blog").glob("*.md")]
    return lines + ["website/" + f.relative_to(website).as_posix() for f in sorted(sources)
                    if any(n in text for text in [f.read_text(encoding="utf-8", errors="replace")] for n in names)]


def changed_to_paths(changed_files_path: pathlib.Path, base: str, website: pathlib.Path = pathlib.Path("website")) -> list[str]:
    """Read a newline-separated file of changed git paths and return URLs."""
    lines = [line.strip() for line in changed_files_path.read_text().splitlines()]
    shared = any(SHARED.match(line) for line in lines)
    lines = with_touched_pages(lines, website)
    urls: list[str] = []
    seen: set[str] = set()
    for line in lines:
        line = line.strip()
        if line.startswith("website/assets/blog/") and line.endswith(".md"):
            path = "/blog/posts/" + pathlib.PurePosixPath(line).stem
            if path not in seen:
                seen.add(path)
                urls.append(base + path)
            continue
        if not line.startswith("website/") or not line.endswith(".html"):
            continue
        rel = line[len("website/"):]
        parts = pathlib.PurePosixPath(rel).parts
        if not parts or parts[0] in EXCLUDE_TOP_DIRS:
            continue
        if pathlib.PurePosixPath(rel).name in EXCLUDE_NAMES:
            continue
        if rel in EXCLUDE_PATHS:
            continue
        if pathlib.PurePosixPath(rel).name == "index.html":
            path = ("/" + parts[0]) if len(parts) == 2 else "/"
        elif len(parts) == 1:
            path = "/" + pathlib.PurePosixPath(rel).stem
        else:
            continue  # Nested non-index page; skip
        if path not in seen:
            seen.add(path)
            urls.append(base + path)
    return urls + [base + p for p in SAMPLE_PAGES if shared and p not in seen]


def self_test():
    import tempfile
    root = pathlib.Path(tempfile.mkdtemp())
    site = root / "website"
    for name, text in {"index.html": "", "a.html": "<img src=assets/images/x-640.webp>", "b.html": "", "c/index.html": "",
                       "blog/post.html": "", "assets/blog/p.md": "![](/assets/images/x-640.webp)", "assets/blog/q.md": ""}.items():
        (site / name).parent.mkdir(parents=True, exist_ok=True)
        (site / name).write_text(text)

    def urls(*changed):
        (root / "changed.txt").write_text("\n".join(changed))
        return changed_to_paths(root / "changed.txt", "", site)

    assert urls("website/b.html", "website/c/index.html", "README.md") == ["/b", "/c"]
    assert urls("website/assets/blog/q.md") == ["/blog/posts/q"]
    assert urls("website/assets/images/x-640.webp") == ["/a", "/blog/posts/p"]
    assert urls("website/assets/images/unused.webp", "website/scripts/i18n/es.json", "website/scripts/test-x.py") == []
    assert urls("website/assets/data/reviews.json") == []
    for shared in ("assets/js/app.js", "assets/css/app.css", "assets/data/header.json", "_headers", "scripts/inject-seo.py", "blog/post.html",
                   "tailwind.config.js", "assets/blog/index.json"):
        assert urls("website/" + shared) == SAMPLE_PAGES, shared
    both = urls("website/assets/css/app.css", "website/index.html")
    assert both.count("/") == 1 and set(both) == set(SAMPLE_PAGES)
    real = pathlib.Path(__file__).resolve().parents[2] / "website"
    missing = set(SAMPLE_PAGES) - set(collect_pages(real))
    assert not missing, f"sample pages that no longer exist: {missing}"
    print("self-test ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="https://beta.ontargetaba.com")
    ap.add_argument("--website-dir", default="website")
    ap.add_argument("--shard", type=int, default=None, help="0-indexed shard")
    ap.add_argument("--total", type=int, default=6, help="Total shards")
    ap.add_argument("--count", action="store_true", help="Print page count and exit")
    ap.add_argument("--changed-files", default=None,
                    help="File of git-diff paths; maps HTML pages and blog .md posts to URL paths")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()

    if args.self_test:
        return self_test()

    base = args.base_url.rstrip("/")

    if args.changed_files:
        cf = pathlib.Path(args.changed_files)
        if not cf.exists():
            sys.exit(0)  # No changed files file → nothing to print
        for url in changed_to_paths(cf, base, pathlib.Path(args.website_dir)):
            print(url)
        return

    website = pathlib.Path(args.website_dir)
    if not website.exists():
        print(f"::error::website dir not found: {website.resolve()}", file=sys.stderr)
        sys.exit(1)

    pages = collect_pages(website)

    if args.count:
        print(len(pages))
        return

    if args.shard is not None:
        pages = [p for i, p in enumerate(pages) if i % args.total == args.shard]

    for p in pages:
        print(base + p)


if __name__ == "__main__":
    main()
