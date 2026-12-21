#!/usr/bin/env bash
# Cloudflare Pages build entry point.
#
# Set this as the build command in the CF Pages project settings:
#   Build command:     bash build.sh
#   Build output:      .            (deploy from /website)
#   Root directory:    /website     (project lives in a subfolder)
#
# Steps:
#   1. Re-scan assets/blog/*.md and rebuild assets/blog/index.json
#   2. Generate per-page Open Graph SVGs into assets/og/ (Node, no deps)
#   3. Re-inject schema.org JSON-LD + OG/Twitter meta into every HTML page,
#      then bake the header (header.json) into every page that uses header.js
#      and the footer (footer.json) into every page with a #site-footer slot
#   4. Fetch self-hosted webfonts (idempotent) and sweep HTML to remove
#      Google Fonts requests + inject the preload tag.
#   5. Sweep HTML for the skip-to-content accessibility link.
#   6. Copy the built blog/post.html to blog/posts/<slug>.html per post,
#      with that post's title/description/og tags in the raw head and the
#      article pre-rendered (Node: scripts/render-blog-posts.mjs)
#   6b. Write the translated pages from the finished English ones (scripts/i18n/)
#   7. Re-generate sitemap.xml from index.json + the static-page registry
#   8. Push fresh URLs to IndexNow (Bing / Yandex / Seznam / Naver)
#
# The IndexNow ping is non-fatal: if the API is down or rate-limits the
# deploy still succeeds. Pass `--all` (via SITEMAP_FULL_PING=1) on first
# deploy or after a large content change to submit every URL.

set -e

cd "$(dirname "$0")"

echo "==> Building blog index..."
python3 scripts/build-blog-index.py

echo "==> Baking all post links into blog.html (crawler / no-JS index)..."
python3 scripts/bake-blog-links.py

echo "==> Generating per-page Open Graph SVGs..."
node scripts/gen-og-images.mjs

echo "==> Re-injecting SEO meta + JSON-LD..."
python3 scripts/inject-seo.py

echo "==> Baking the site header into every page..."
python3 scripts/bake-header.py

echo "==> Baking the site footer into every page..."
python3 scripts/bake-footer.py

echo "==> Baking parent reviews (assets/data/reviews.json) into every reviews section..."
python3 scripts/bake-reviews.py

echo "==> Ensuring self-hosted fonts..."
bash scripts/setup-fonts.sh

echo "==> Sweeping HTML for self-hosted-font references..."
node scripts/selfhost-fonts.mjs

echo "==> Sweeping HTML for skip-to-content links..."
node scripts/add-skip-link.mjs

echo "==> Optimizing images (PNG -> WebP)..."
python3 scripts/optimize-images.py

echo "==> Compiling Tailwind stylesheet (assets/css/tailwind.css)..."
node scripts/build-tailwind.mjs

echo "==> Optimizing pages (Tailwind stylesheet link + preload/prefetch)..."
python3 scripts/optimize-pages.py

echo "==> Blog hero WebPs for new posts (needs Pillow; committed ones are kept)..."
python3 scripts/build-blog-hero-webp.py || echo "  ! build-blog-hero-webp failed; posts fall back to the original hero"

echo "==> Writing a static page per blog post (link previews)..."
python3 scripts/build-blog-pages.py

echo "==> Building the translated pages (/es/, /ar/, ...) and their hreflang links..."
python3 -c "import bs4" 2>/dev/null || python3 -m pip install --quiet "beautifulsoup4>=4.12,<5"
# A preview build fails when new English wording has no translation (CLAUDE.md, "Translations"), which turns the
# PR's Cloudflare Pages check red. main never fails on it: an /admin edit must still go live.
if [ "${CF_PAGES_BRANCH:-}" != "main" ]; then
  python3 scripts/build-i18n.py --check
fi
python3 scripts/build-i18n.py

echo "==> Building sitemap.xml + robots.txt..."
python3 scripts/build-sitemap.py

echo "==> Pinging IndexNow..."
if [ "${SITEMAP_FULL_PING:-0}" = "1" ]; then
  python3 scripts/indexnow-ping.py --all || true
else
  python3 scripts/indexnow-ping.py || true
fi

echo "==> Build complete."
