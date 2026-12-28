# CLAUDE.md

Context-only notes for future Claude sessions. Things you can't infer from
just reading the folder — facts the user stated in conversation, decisions
that were made, and integrations that are wired up to specific live IDs.

---

## Who / where

- **Client:** On Target ABA (the user's own company). User email: `nate.karr@ontargetaba.com`.
- **Live legacy site:** https://ontargetaba.com (WordPress + Elementor + Fluent Forms + Jotform + Hotjar + Facebook Pixel + GTM-N2RP5GST / GTM-W42536PM).
- **Redesigned static site (this repo):** https://github.com/OnTargetDevs/OnTargetABA.com — `main` branch. (Originally forked from `Shalom-Karr/OnTargetABA.com`; the company-org fork is now canonical and deploys from there.)
- **Deployed preview:** originally `website.ontargetnotes.com` on a personal CF account. The project has since moved to a **company CF account** (`Joshua@ontargetaba.com's Account`, account ID `8c5c2baf2cd46499b5989ef288febd82`), Pages project name **`ontargetaba`** (not `ontargetaba-com`), serving at `https://ontargetaba.pages.dev` and the custom domain `https://beta.ontargetaba.com`. Production source: `OnTargetDevs/OnTargetABA.com`, branch `main`.
- **Figma source of truth** for visual direction: file `1BS1Qg0H4ToqKZXLAeNX1P` ("On Target ABA"). The node IDs we previewed in earlier sessions were `32-2` (home), `634-2` (about), `634-194` (services), `634-457` (Cleveland location), `634-666` (careers). Figma proto links require login — if a future session needs to look at the board again, drive Chromium via Playwright and re-introduce a small screenshot helper.

## Locations + phone numbers (real, not placeholders)

| Region | Address | Phone |
|---|---|---|
| Main / general | — | **(888) 989-5011** |
| Murray, Utah | 5444 South Green Street, Murray, UT 84123 | (385) 550-3500 |
| Cleveland / Mayfield | 767 Beta Dr, Suite C, Mayfield Village, OH 44143 | (216) 343-1198 |
| Columbus / Airport School Age | 2760 Airport Dr, Suite 110, Columbus, OH 43219 | (614) 681-1030 (Columbus main number until its own number is settled) |
| Columbus / Airport Early Learners | 2740 Airport Dr, Suite 240, Columbus, OH 43219 | (380) 333-3237 |
| Columbus / Worthington | 130 E Wilson Bridge Rd, Suite 200, Worthington, OH 43085 | (614) 681-1030 |

Hours at all clinics: **Mon–Fri 8:00 AM – 5:00 PM**.

Do not name the founder anywhere on the site (Nate 2026-12-08: she does not want to be on it). Credit clinical work to "the On Target ABA clinical team"; name only the directors on meet-the-team.

## Brand palette (2026 designer palette, nudged in 2026-11)

Designer's 2026 palette: deep teal `#08424C`, coral `#F55050`, teal `#6CBCAF`, yellow `#F2C50C`, blush `#F4C0BD`, cream `#F7F5DA` / `#FBFAEA`. The site applies it as a nudge, not a rebrand: tokens live in `website/assets/css/app.css` (`:root --c-*`) and are mirrored in `website/tailwind.config.js` (rebuild `assets/css/tailwind.css` with `node scripts/build-tailwind.mjs`). Text-carrying tokens are AA-safe shades; the exact brand coral/teal are the `-bright` tokens and are decoration only (white text on `#F55050` is 3.4:1, on `#6CBCAF` 2.2:1).

| Token | Hex | Purpose |
|---|---|---|
| `cream` | `#FBFAEA` | Warm page background |
| `ink` | `#08424C` | Body type, headings, footer, primary dark surfaces |
| `ink-soft` | `#2D5257` | Secondary body text |
| `teal` | `#36776D` | Icon tiles / cards with white text (brand teal darkened for AA) |
| `teal-bright` (CSS only) | `#6CBCAF` | Blobs, target rings, and decorative fills: icon/number tiles (`.grid.place-items-center.bg-teal.text-white`) and `.deco-teal` cards, where content switches to ink (4.99:1) |
| `teal-deep` | `#0B5961` | Emphasis text, dark gradient ends |
| `coral` / `coral-btn` | `#C73636` | CTAs, coral text, coral cards (brand coral darkened for AA) |
| `coral-bright` (CSS only) | `#F55050` | Blobs, rings, dots, glows, launcher |
| `coral-deep` (CSS only) | `#A62C2C` | Coral button hover |
| `sun` | `#F2C50C` | Secondary CTA (ink text), accents |
| `sage` | `#C5E0D5` | 5th accent — backgrounds, sage-soft cards |
| `mute` | `#52676B` | Muted text (AA on cream, white and every soft tint) |

The Google Ads landing pages (`*-lp-g*`, `*-g-lp`, `on-target-aba-autism-testing-autism-evaluations`, `thank-you-confirmation`) carry their own `:root` variables inside their `<style>` block; only those variables were nudged. Their scripts, GTM, Jotform iframes, `tel:` links and `data-*` attributes stay byte-identical.

The display font in the Figma is a chunky humanist (Recoleta-style). Closest free fit is Bricolage Grotesque or Caprasimo. **The current site uses Fraunces and stays on Fraunces** — the user previewed a Bricolage Grotesque swap in `demo.html` and explicitly rejected it. Don't propose this swap again.

Similarly, the user **rejected the big yellow-sun hero device** (large `#F4C842` circle behind a child photo, riffed from the Figma board). Keep the existing target-mark + blob hero treatments.

## Logo — IMPORTANT

The site uses the **2026 wordmark** (navy bullseye "On", coral "Target", teal "ABA"; Nate 2026-11-01). The old cartoon mark (kids around a target, mirrored from the WordPress `footerImg.png`) is retired: do not bring it back, and do not generate a new logo either. Every logo file is derived from Joshua's master `joshua_no_backgrnd_black_target_2026-10-12.png` (2550x610, transparent), trimmed to its alpha bounding box with the aspect ratio kept (6.11:1):

| File | What it is | Used by |
|---|---|---|
| `assets/images/logo-2026.png` | Wordmark, 734x120 | Header (`header.json`, baked into each page by `scripts/bake-header.py`; same markup as `header.js`). Sized by `.ota-logo` in `app.css` (Nate 2026-12-03: further left, bigger): 270 px wide on phones, 300 px 640-1279, 236 px at 1280, 260 px from 1440; it may shrink, never scroll sideways. JSON-LD `logo`/`image`, team placeholders |
| `assets/images/logo-2026-mark.png` | The bullseye alone, transparent, 120x120 | Not used by the header any more (the wordmark shows at every width) |
| `assets/images/logo-2026-on-dark.png` | Same wordmark with the navy recoloured white | Footer (`bg-ink`) via `footer.json` / `ota-footer-data` |
| `lp-assets/uploads__2026__02__Logo1.svg` | SVG wrapper around a 489x80 PNG of the wordmark (no true vector source exists) | Google Ads landing pages + thank-you-confirmation |
| `assets/images/og-default-2026.png` | 1200x630 social card, wordmark on cream `#FAF5E6` | Default `og:image` / `twitter:image` |
| `assets/images/favicon-2026.svg` | True vector bullseye (radii measured from the wordmark's "O"), navy `#08424C` on white | Favicon |
| `favicon.ico` (16/32/48), `favicon-2026-32x32.png`, `favicon-2026-192x192.png`, `favicon-2026-270x270.png`, `apple-touch-icon.png` (180) | The bullseye rendered from the same geometry; the 180/192/270 sizes sit on an opaque white square so iOS and maskable icons don't get a black fill | `<link rel=icon>`, `manifest.json`, apple-touch-icon |

**Any image swap needs a NEW file name (logos, team photos, everything under `/assets/images/`).** `_headers` serves `/assets/images/*` as `max-age=31536000, immutable`, so replacing a file's content at the same path leaves returning visitors on the old image for up to a year. That is why the 2026 files have new names. The old paths (`footerImg.png`, `favicon.svg`, `favicon-32x32.png`, `-192x192.png`, `-270x270.png`) still exist, overwritten with the 2026 artwork, only so stale cached HTML shows the new logo too; nothing references them. The `assets/images/wp/` copies are untouched archival mirrors of the WordPress uploads (`asset-manifest.json`).

Give every logo `<img>` `width`/`height` attributes at the 6.11:1 aspect so the header doesn't shift on load. Insurance/payer logos are separate files; never touch them in a logo swap.

## Jotform IDs (production forms — already in use on the live site)

These are the real Jotform IDs you should embed in the corresponding pages:

| Page | Form ID | Embed script |
|---|---|---|
| `pre-intake-form.html` | `213614603878157` | `<script src="https://form.jotform.com/jsform/213614603878157"></script>` |
| `contact.html` | `210615141890045` | `<script src="https://form.jotform.com/jsform/210615141890045"></script>` |
| `autism-testing.html` (eval scheduler) | `260534406459156` | `<script src="https://form.jotform.com/jsform/260534406459156"></script>` |
| `job-application.html` + `employment-application.html` (job application) | `210610411740034` | `<script src="https://form.jotform.com/jsform/210610411740034"></script>` |

When you embed, wrap the form in a styled container (matching `.bg-white ring-1 ring-line rounded-3xl shadow-soft p-6`-style) so it drops into the design language. Pages do NOT include the Jotform `jsform` script: they carry a `<div data-jotform-id="<id>" data-jotform-min-height="700">` holding a `[data-jotform-placeholder]` "Loading…" div, and `assets/js/app.js` mounts a direct `https://form.jotform.com/<id>` iframe the moment it runs, turns the placeholder into a spinner overlay (`.jot-loading` in `app.css`) that stays until Jotform posts its first `setHeight:<px>:<id>` message or the iframe's load event fires, and after 20 s swaps the label for an "Open the form in a new tab" link (Nate 2026-10-19: the contact form showed a blank card for up to ~9 s on a cold load). The same listener fires the GA4 `form_submission` event on `submission-completed`.

## "AI intake agent" = lead-bot widget

When the user says "the AI intake agent from ontargetaba.com," they mean the floating widget in the bottom-right of every page on the legacy site. Its DOM shows iframes named:
- `lead-bot-launcher`, `lead-bot-avatar`, `lead-bot-notification`, `lead-bot-engagement`, `lead-bot-message-frame`

This isn't a Crisp / Intercom / Drift widget — the class naming is unique. Probably a custom or white-labeled lead-gen chat. **No vendor identifier is in the page source** I've seen so far, so when building an equivalent, build it as a standalone component (don't try to embed someone else's SDK). Style it as a floating launcher → chat panel that triages and links to the appropriate Jotform.

## Blog architecture

**161 blog posts** live as markdown with YAML frontmatter in `website/assets/blog/{slug}.md` and render at runtime in `website/blog/post.html` via `marked.js` + `DOMPurify` (same pattern as the user's other project, `~/Downloads/Claude/Agudah-MD/posts.html`).

Two derived artifacts:
- `website/assets/blog/index.json` — generated by `scripts/build-blog-index.py`. The blog landing page and post-page "related" widget both fetch this.
- The frontmatter format the post template parses: `title`, `date` (YYYY-MM-DD), `category`, `author`, `hero_image`, `excerpt`, `read_time`, `source_url`.

The original WordPress scrape that produced these .md files is no longer in the repo — `build.sh` regenerates `index.json` from whatever .md files are present, so adding/removing posts is just edits in `assets/blog/`. Re-run `python scripts/build-blog-index.py` whenever those files change.

## Reference projects (these are other repos by the same user)

If you're stuck on a pattern, check these in order:

1. **`~/Downloads/Claude/Agudah-MD/`** — the cleanest reference for: markdown blog post rendering (`posts.html`), prose styling, Tailwind extension, sticky table-of-contents, reading progress bar, share buttons.
2. **`~/Downloads/Claude/newbridgesaba/`** — Tailwind-via-CDN + AOS + Alpine.js patterns, glass-nav backdrop, schema.org JSON-LD breadcrumbs.
3. **`~/Downloads/Claude/Darabaner-ABA-Website/`** — another ABA brand site by the same user; useful for cross-checking voice and CTA patterns.

## Translations (standing rule, Nate 2026-12-21)

**Whenever a page changes, the same change goes to every language version in the same PR, translated. No English-only follow-ups.** The languages must never drift from the English pages.

The 18 main service and city pages exist in the languages listed in `website/scripts/i18n/languages.json` (`/es/`, `/ar/`, `/so/`, ...). `website/scripts/build-i18n.py` writes them on every deploy from the finished English pages, so layout, photos, links, phone numbers and scripts carry over by themselves. **Only wording needs work.** The pages themselves are not in git: never edit or commit `website/es/` and the rest.

For every change that touches wording on those pages, the header, the footer or the announcement bar:

1. Make the English change. Run the page steps from `website/`: `inject-seo.py`, `bake-header.py`, `bake-footer.py`, `bake-reviews.py`, `optimize-pages.py` (all in `scripts/`).
2. `python3 scripts/build-i18n.py --missing` writes `i18n-missing.json` with the untranslated English per language.
3. Translate each piece into every language: same meaning, same strength of claim ("most", "may", "short wait times" stay exactly as cautious), same digits, every `<gN>` / `<xN/>` tag kept, names of insurers, programs, streets and people left in English. No promise of service in that language.
4. `python3 scripts/build-i18n.py --add ../i18n-missing.json`, then `--prune` to drop wording no page uses.
5. `python3 scripts/build-i18n.py --check` must pass. Every preview build runs it, so a PR that leaves a language behind gets a red Cloudflare Pages check. Never merge past that.
6. Undo the page steps' edits to the HTML you did not mean to change, and commit the `scripts/i18n/*.json` files with the English change.
7. Look at the changed page in Arabic (right to left) and one other language, at 390 px and on desktop.

A new page joins by adding its slug to `pages` in `languages.json`; a new language by adding its entry, its words file and its line in `LANGS` in `assets/js/header.js`. A language with `"hold"` is translated but not published: Tongan and Samoan wait for a native speaker. Parent reviews stay in the parent's own English (`keep_english.json`). The Jotform forms, blog posts and ad landing pages are English only.

Edits made in `/admin` go straight to `main`, where the check does not block. Until they are translated, the changed sentence shows in English on the translated pages, and the next PR's check goes red until someone adds it. The translation is due the same day.

## Deployment (Cloudflare Pages)

Host is CF Pages — **not Vercel**. Don't ship `vercel.json`; it's noise.

Project settings to verify in the CF dashboard
(account `8c5c2baf2cd46499b5989ef288febd82`, project `ontargetaba`):
- **Root directory:** `/website` (the project lives in a subfolder)
- **Build command:** `bash build.sh`
- **Build output directory:** `.` (deploy from `/website` itself)

⚠️ The new CF account inherited the source connection but **NOT** the
build settings. After any new-account migration (or any time you find
that `sitemap.xml` is stale or OG images are missing for new posts),
verify `build_command` is set to `bash build.sh` and `destination_dir`
to `.`. The PATCH:

```bash
TOKEN=$(awk -F'"' '/oauth_token/{print $2}' \
  "$APPDATA/xdg.config/.wrangler/config/default.toml")
curl --ssl-no-revoke -X PATCH \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"build_config":{"build_command":"bash build.sh","destination_dir":".","root_dir":"website"}}' \
  https://api.cloudflare.com/client/v4/accounts/8c5c2baf2cd46499b5989ef288febd82/pages/projects/ontargetaba
```

`build.sh` chains the maintenance scripts so every push refreshes the
derived artifacts (blog index → sitemap → IndexNow ping). Override the
default 14-day IndexNow window with `SITEMAP_FULL_PING=1` (env var in
the CF dashboard) to ping every URL after a large content change.

### Routing files (CF Pages reads these from the deploy root)

- **`_redirects`** — has **no** `/blog/posts/*` rewrite. Each post is a real
  file, `blog/posts/{slug}.html`, written at build time by
  `build-blog-pages.py`; an unknown slug gets `blog/posts/404.html` (the
  template, served by CF Pages as the nearest 404). **Do not** add a
  `/blog/posts/*` 200 rewrite back: on CF Pages it wins over the static
  files and every post loses its own link preview.
- **`_headers`** — security headers (CSP-lite), correct MIME types for
  `sitemap.xml` / `robots.txt` / the IndexNow key file, long cache for
  immutable images, short cache for blog markdown.

### IndexNow

- **Key:** `c8f5d3a1e947b2f6a4c1b9d8e6f3a2b5`
- **Key file:** `website/c8f5d3a1e947b2f6a4c1b9d8e6f3a2b5.txt` at the
  deploy root (search engines GET this to verify ownership).
- **Endpoint:** `https://api.indexnow.org/IndexNow` (fan-out to Bing,
  Yandex, Seznam, Naver, and any other participating crawlers).
- **Default behavior:** `scripts/indexnow-ping.py` parses `sitemap.xml`
  and submits every URL whose `<lastmod>` falls within the last 14 days.
  Pass `--all` for an initial submission of every URL.
- **Failure mode:** non-fatal. A failed ping logs a warning but doesn't
  break the deploy.

## The scripts folder is load-bearing

`website/scripts/` holds idempotent maintenance scripts. Each one operates on `website/` from a sibling directory:

| Script | What it does |
|---|---|
| `download-assets.ps1` | Downloads a manifest of asset URLs to `assets/images/`. Emits `assets/asset-manifest.json`. Was originally used when migrating from WordPress; kept for re-mirroring rounds. |
| `recolor.ps1` | Swaps any old palette hex values across HTML/CSS/SVG to the current brand palette. |
| `swap-logo.ps1` | No longer in the repo. Historically replaced the early placeholder lockup with `footerImg.png`; the logo now lives at `logo-2026.png`. |
| `fix-encoding.ps1` | Normalizes UTF-8 (writes BOM), decodes mojibake (`â†'` → `→`), replaces literal Unicode glyphs with HTML entities so the page renders even if a server picks the wrong charset. **Run this any time after agents touch HTML.** |
| `sync-tailwind-config.ps1` | Rewrites the inline `<script>tailwind.config = {...}</script>` block in every page to match the current palette. |
| `qa-check.ps1` | Sweeps for broken local links, missing image references, leftover old palette hex. |
| `audit-onpage.py` | HTTP-based on-page SEO sweep (titles, canonicals, headings, images, JSON-LD, orphans, placeholders). Re-run: `python scripts/audit-onpage.py --site https://ontargetaba.pages.dev`. |
| `inject-seo.py` | Re-injects schema.org JSON-LD `@graph` + OpenGraph + Twitter + canonical meta into every page. Idempotent (uses `<!-- auto-seo-start -->` / `<!-- auto-seo-end -->` markers). Visual breadcrumbs are now rendered by `assets/js/header.js` and no longer injected here. |
| `bake-header.py` | Runs in `build.sh` right after `inject-seo.py`. Renders the header `header.js` would draw (announcement bar, nav with the page's active link, mobile panel, breadcrumb when the page has no static one) from `assets/data/header.json` into every page that loads `header.js`, replacing `<div id="site-header"></div>`. Idempotent (`<!-- ota-header-baked-start -->` / `-end -->`); moves an `auto-crumb` block that `inject-seo.py` dropped inside the baked block back out. `header.js` sees `header[data-ota-baked]` and only wires the menu and the sticky call bar. Admin header edits (a PR to `header.json`) are baked by the next deploy; re-run it locally after editing `header.json` or the markup in `header.js` (keep the two in step). Desktop menus come from `navGroups` in `header.json` (dropdowns from 1024 px; `<details>` rows on phones); their CSS lives in `assets/css/header.css`, which the bake inlines as `<style id="ota-hdr-css">` (header.js links the file only on a page it renders itself). |
| `bake-footer.py` | Runs in `build.sh` right after `bake-header.py`. Renders the footer `footer.js` would draw (logo, tagline, phone, legal links, the four link columns, copyright with the build year in `[data-year]`, the "Built by" credit) from `assets/data/footer.json` into every page that loads `footer.js` and has the `<div id="site-footer" aria-busy="true"></div>` slot, replacing the slot. The markup is byte-for-byte what `footer.js` `render()` returns, so crawlers, link checkers and no-JS visitors get every footer link (the legal pages linked only from the footer were audited as orphans). `footer.js` finds no slot and does nothing; `app.js` still stamps the current year. Idempotent (`<!-- ota-footer-baked-start -->` / `-end -->`). Pages with their own footer have no slot and are untouched; the Google Ads landing pages and thank-you pages are skipped by name (`AD_PAGES_RE`) even when they carry the slot, so they stay byte-identical. `footer.json` stays the one source (admin footer edits are baked by the next deploy); keep `render_footer()` and `footer.js` `render()` in step. |
| `bake-reviews.py` | Runs in `build.sh` right after `bake-footer.py`. Renders `assets/data/reviews.json` (the one list of parent reviews) into the reviews section of every page listed under `pages`, between `<!-- ota-reviews-start -->` / `<!-- ota-reviews-end -->`, and adds `assets/css/reviews.css` + `assets/js/reviews-rail.js` (sideways row of equal-height cards, prev/next buttons, never auto-scrolls). Every page shows every review (Nate 2026-12-07): its own listed reviews first, then `fill_order`, then any review not yet placed. To add a review, add it to the JSON and re-run the script; it appears on every listed page. A listed page with no marker block yet is skipped with a note, not an error. Privacy rule (Nate 2026-12-07): no names, initials or avatars; credit "Parent · Google review", "Parent · via Facebook" or "Parent review"; a child's name, diagnosis level, school or therapist name is cut and marked with an ellipsis. Idempotent. |
| `build-blog-index.py` | Generates `assets/blog/index.json` from `assets/blog/*.md` frontmatter. |
| `build-blog-hero-webp.py` | Runs in `build.sh` just before `build-blog-pages.py`. Writes a 960 px WebP beside each post's `hero_image` (`<stem>-960.webp`, q72, alpha kept). `build-blog-pages.py` serves it as the hero (`fetchpriority="high"`, `data-hero` = the original so `post.html` JS leaves it alone) and as the related-post thumbnails; the original stays the `og:image`. The hero is the LCP element on phones and the originals were 0.3-2.7 MB. The WebPs are committed because Pillow may be missing in the CF build; **after adding a post with a new hero image, run `python scripts/build-blog-hero-webp.py` and commit the WebP.** Idempotent. |
| `build-blog-pages.py` | Runs in `build.sh` after `optimize-pages.py`. Copies the fully built `blog/post.html` to `blog/posts/{slug}.html` for every post in `index.json`, with that post's title, description, canonical, `og:*` and `twitter:*` (image = absolute `hero_image`, else `og-default-2026.png`) in the raw head, so Facebook/LinkedIn/iMessage previews work without JS. The article, TOC, header block and related posts are pre-rendered into the body (markdown rendered by `render-blog-posts.mjs` with the vendored marked + `assets/js/post-shape.js`, the same code the template runs in the browser), so posts paint with no loader and no client-side render. Also writes `blog/posts/404.html` (unchanged template) for unknown slugs. Output is git-ignored. |
| `build-sitemap.py` | Reads `index.json` + the static-page registry → emits `sitemap.xml` and `robots.txt`. |
| `indexnow-ping.py` | Submits recent (last 14d) URLs from `sitemap.xml` to api.indexnow.org. `--all` pings every URL. |
| `embed-jotforms.py` | Swaps placeholder forms for real Jotform `jsform` embeds. Idempotent. |
| `add-blog-nav.py` | Inserts a Blog link into the desktop nav on every page. Idempotent. |
| `optimize-pages.py` | Self-hosts Tailwind (`assets/vendor/tailwind.js` — production warning stripped), injects `<meta name="view-transition">`, preloads `header.json`/`pages.json`, and adds speculation rules that prefetch the top-nav destinations when a visitor hovers or presses a link to one (eager `<link rel="prefetch">` until 2026-12-07; it fetched 8 documents, with redirects, before first paint). Idempotent via `auto-perf-start`/`auto-perf-end` markers. It also inlines the admin-pasted `assets/data/head-scripts.json` snippet into every public page. That snippet carries the **tag-timing wrappers set by the ads lane on 2026-10-20**: the Google tag (gtag.js for G-PHLC29WGVN, G-D3RBZZ5WPL, AW-354317910) is fetched after the window `load` event, never on a tap/scroll (that loses the Google click cookie), immediately on `/thank-you` and `/thank-you-confirmation`, with a 5 s fallback for pages whose load is held by a Jotform iframe; Hotjar loads on the first interaction; WhatConverts is untouched. Keep the wrappers when the snippet changes (`/admin/head-scripts.html` says so too); verify with the Playwright check described in PR #26. |

**Order when running a refresh:** `download-assets` → `swap-logo` → `recolor` → `sync-tailwind-config` → `fix-encoding` → `inject-seo` → `build-blog-index` → `qa-check`.

`optimize-pages.py` MUST run *after* every HTML-touching script
(`inject-seo`, `selfhost-fonts`, `add-skip-link`) or its idempotent
markers can be clobbered. `build.sh` orders it correctly between
`add-skip-link.mjs` and `build-sitemap.py` — don't reorder. The one HTML
writer after it is `build-blog-pages.py`, which only copies the finished
`blog/post.html`, so it must stay last.

For end-to-end common-issue diagnosis (1101, redirect_uri_mismatch,
NXDOMAIN caching, empty `build_command`, wrangler-login deadlocks),
see `docs/TROUBLESHOOTING.md`.

### Open Graph image pipeline

Per-page 1200x630 OG share images are generated at build time by
`scripts/gen-og-images.mjs` (Node ESM, stdlib only — CF Pages always has
Node). Output lives in `website/assets/og/`: `home.svg`, `about.svg`,
`autism-testing.svg`, `our-services.svg`, `locations.svg`, `contact.svg`,
plus `blog-{slug}.svg` for every entry in `assets/blog/index.json`.

The SVGs are pure templated XML — cream background, a sun arc top-right, a
coral blob bottom-left, a white rounded card with the post title (Fraunces,
wrapped to 3 lines), the "ON TARGET ABA · BLOG" eyebrow, and a bullseye mark
in the corner. No Pillow/Sharp/Canvas dependency.

`inject-seo.py` picks up the per-page SVG automatically (its
`resolve_og_image()` looks for `assets/og/{page-slug}.svg` and falls back
to `og-default-2026.png` if none exists). The blog post template
(`blog/post.html`) sets `og:image`/`twitter:image` to
`/assets/og/blog-${slug}.svg` at runtime and falls back to `og-default-2026.png`
if the SVG fails to load. The script is idempotent (mtime-vs-index.json
check) and runs after `build-blog-index.py` in `build.sh`.

## UX + perf improvements (June 2026)

Four shipped changes that the build pipeline now enforces on every deploy:
**Self-hosted fonts** — `assets/fonts/` holds Latin-only woff2 files for
Plus Jakarta Sans + Fraunces (five weights each; both families are
variable fonts so the per-weight files are copies of one master).
`scripts/setup-fonts.sh` downloads them with a Chrome UA at build time,
`scripts/selfhost-fonts.mjs` strips the Google Fonts `<link>` and
`<preconnect>` tags from every HTML page and injects a
`<link rel="preload" as="font" ...plus-jakarta-sans-600.woff2 crossorigin>`
above the `app.css` link. `@font-face` declarations live at the top of
`assets/css/app.css`: since 2026-12-07 ONE rule per family
(`font-weight: 400 800`) pointing at the `-600` file, because one rule per
weight made browsers download the same variable file up to five times.
Pages preload only `plus-jakarta-sans-600` and `fraunces-600`;
`selfhost-fonts.mjs` repoints any other-weight preload and drops duplicates. **Skip-to-content link** — `scripts/add-skip-link.mjs`
inserts `<a href="#main-content" class="skip-link">Skip to main content</a>`
as the very first element inside `<body>` of every page, and adds
`id="main-content"` to the first `<section>` after `</header>` (which is
the first section after the breadcrumb on pages that have one); CSS lives
in `app.css` under the `:focus-visible` block. **Deferred lead-bot** —
the chat widget moved from `app.js` IIFE 2 into its own
`assets/js/leadbot.js`. `app.js` now lazy-loads it via
`requestIdleCallback` (or `setTimeout(1500)`) and on first user
interaction (`mousemove`/`touchstart`/`keydown`/`scroll`). The loader
prefixes the src with `../` when `location.pathname` includes `/blog/`,
covering both `/blog/post.html` and the `/blog/posts/{slug}` rewrite
(which sets `<base href="/blog/">`). **Call-CTA on form pages** —
`pre-intake-form.html`, `contact.html`, and `autism-testing.html` each
have a `data-call-cta` sidebar card next to the Jotform with the
"Prefer to talk?" eyebrow, a 3-bullet reassurance list (live pickup /
insurance on the call / start in 72 hours), a coral phone button
(`(888) 989-5011` on the first two pages, `(385) 550-3500` on
autism-testing) and "Mon–Fri 8:00 AM – 5:00 PM" hours. The standard
layout is `grid lg:grid-cols-3 gap-8 items-start` with Jotform
`lg:col-span-2` and the sticky aside `lg:col-span-1 lg:sticky lg:top-24`;
`contact.html` stacks the call card under the form instead because its
right column already hosts location cards. Build order in `build.sh`:
`setup-fonts.sh` → `selfhost-fonts.mjs` → `add-skip-link.mjs`.

## Things the user has corrected / preferred

- **Real customer reviews only** — don't fabricate testimonials. They live in `website/assets/data/reviews.json`. Never name a child. A parent's name may stand with a review only when the review is public and the parent agreed to our using it (N.K., 2026-12-25). Nothing comes off the site without an order: a review whose source is missing is a question to the owner, not a reason to remove it.
- **Markdown blog rendering at runtime** — the single `blog/post.html` template + the `marked.js`/DOMPurify pattern, like Agudah-MD. Never commit per-post HTML. The build-time copies in `blog/posts/` carry the head meta and the pre-rendered article (2026-12-07); edit the template, `assets/js/post-shape.js` or the build scripts, never the copies.
- **No puzzle-piece imagery** for autism content — the autism community has moved away from it. Stick to the brand's target/bullseye + warm photography.
- **HTML entities for arrows / em-dashes / quotes** in body text — protects against mojibake when a CDN or server picks the wrong charset. `fix-encoding.ps1` enforces this.
- **Move tools to `scripts/`** — keep the website folder clean of `.ps1` / `.py` build artifacts.
- **The user owns the Figma file and the blog content** — mirroring is at their explicit direction; preserve wording verbatim.

## Things to ask vs. assume

- **AI widget vendor.** I never identified the "lead-bot" provider with certainty. If the user wants the real widget back (not a custom-built equivalent), ask which service to embed and whether they have a workspace ID / install snippet.
- **Cookie consent.** The original is a Termageddon runtime embed; I built a placeholder shell. If they want real consent flow, get the Termageddon site ID.
- **Form submission target.** The Jotform IDs are wired in this repo, but if the user moves off Jotform, all three pages need updating in lockstep.

## Conventions in this codebase

- **No build step.** Tailwind via CDN; Fonts via Google Fonts; everything else is raw HTML/CSS/JS. Pages must be openable directly from disk with `file://`.
- **Every page is self-contained.** Nav and footer are inlined (not injected via JS) so `file://` works without a fetch.
- **Display font** is loaded via the `.font-display` utility (`Fraunces` currently). Change once in `assets/css/app.css` to swap site-wide.
- **Animations** all gate on `prefers-reduced-motion: reduce`. Keep that pattern.
- **Forms** in the prototype use `onsubmit="event.preventDefault(); ..."` placeholders. The real form lives in Jotform; the styled wrapper is just chrome.

## Admin dashboard

Lives at `/admin` (static HTML + JS in `website/admin/`). Auth is Google OAuth against `ADMIN_EMAILS`; session is a JWT in an HttpOnly cookie. CF Pages Functions in `website/functions/` implement the API + a catch-all draft-preview Function.

Every edit opens a Pull Request on `OnTargetDevs/OnTargetABA.com` &mdash; content does NOT push to `main` directly. The PR is the audit log. See `docs/ADMIN_DASHBOARD.md` for the user-facing walkthrough and `docs/DEPLOYMENT.md` for the env-var checklist.

### Capabilities (as of editor v2)

1. **Create a new page** — `/admin/new-page.html`. Pick a template (built-ins `page-basic`, `page-long-form`, `page-landing` + any custom ones), fill in slug + title + description, optionally mark as draft. Function scaffolds the new `.html`, registers it in `pages.json`, regenerates `sitemap.xml`.
2. **Visually edit any text** — `/admin/page-editor.html?slug=<x>` loads the live URL in an iframe and overlays edit handles on **every** text-bearing element (h1-h6, p, li, td, button, a, span/strong/em with direct text, etc.). Hand-tagged `data-editable` keys take precedence; everything else uses auto-walk keys `auto:t<N>`. Edits queue in the right pane and submit as one PR.
3. **Visual Tailwind text styling** — when a text element is being edited, a floating toolbar appears with toggles for bold/italic/underline/line-through/uppercase, mutually-exclusive groups for size (xs–7xl), font family (sans / display), brand color (8 swatches), and border-radius. Stores the resulting full `className` string on the override so the runtime applies it on every public view.
4. **Hide any section** — every `<section>`, `<aside>`, `<header>`, `<footer>`, `<article>`, `<main>` gets a coral corner toolbar in the editor. Hide writes a `{ type: "section-hide", hidden: true }` override.
5. **Save a section as a template** — same toolbar's "Save as template" action POSTs the section's `outerHTML` to `/api/section-templates/save`, which commits to `assets/templates/sections/{name}.html` via PR.
6. **Replace or insert a saved section template** — the toolbar lists every saved section template; choose Replace (swap in place) or Insert after.
7. **Image edits** — every `<img>` gets an Image handle. Modal accepts file upload (committed to `assets/images/uploads/{yyyy-mm}/{slug}-{hash}.{ext}` via `/api/images/upload`) **or** direct URL paste.
8. **SEO per page** — collapsible panel in the page editor for title, meta description, keywords, canonical, OG title/description/image, Twitter image. Saves to `assets/data/pages/{slug}.seo.json` via `/api/pages/{slug}/seo`; `page-overrides.js` applies them on DOMContentLoaded.
9. **Hide / draft / delete page** — `/admin/pages.html` row actions. Hide / draft flip the corresponding bool in `pages.json` (always serialized as `{ schemaVersion: 1, pages: [...] }`) and regenerate sitemap.xml in the same PR. Delete removes the `.html`, overrides, and registry entry.
10. **Edit header + footer** — form-driven editors at `/admin/header.html` and `/admin/footer.html` that round-trip `assets/data/header.json` / `footer.json`.
11. **Mobile / Tablet / Desktop preview** — viewport toggle in the editor topbar resizes the iframe to 390 / 820 / full-width so you can sanity-check layout on each form factor without leaving the admin.

### The full automation loop

  Save in /admin  →  Function commits files to `admin/<kind>-<slug>-<uuid>` branch
                  →  Function opens PR with the change(s) + regenerated artifacts
                  →  `validate-content.yml` workflow lints frontmatter + JSON
                  →  `auto-merge-admin.yml` watches workflow_run; on success
                     it squash-merges the PR (free-plan equivalent of GitHub's
                     native auto-merge, which Pro-gates private repos)
                  →  push to main triggers CF Pages deploy
                  →  `purge-cache.yml` polls CF deployments for the matching
                     commit; on success it purges the ontargetnotes.com zone
                  →  custom domain serves the new state.

End-to-end is typically 60–120 s. The PR is the audit log; nothing pushes
straight to `main`.

### Architecture quirks worth remembering

- **REPO_PREFIX = "website/"** in `functions/_utils.js`. The site lives in a `website/` subdirectory but CF Pages builds from `website/` as the deploy root — so static fetches at `/assets/...` work, but every GitHub Contents API call from a Function needs the full path. The helper functions prepend it automatically; callers stay clean.
- **All CF Pages env vars must be `secret_text`.** Mixing `plain_text` and `secret_text` in one PATCH to `deployment_configs.production.env_vars` silently drops the `plain_text` ones. Use `secret_text` for everything, even URLs and email allow-lists.
- **OAuth callback URL is `/OAuth/Callback` — case sensitive.** Matches the file-system route at `functions/OAuth/Callback.js`. If you change it, you must change all three: Google Cloud Console allow-list, `GOOGLE_REDIRECT_URI` env var, and the Function file name.
- **`pages.json` shape** is `{ schemaVersion: 1, pages: [...] }`. Every mutation Function writes the wrapper, not a bare array.
- **`assets/blog/index.json`** is the source of truth for `/api/posts`. With 161 posts, walking each `.md` via the Contents API blows CF's per-Function subrequest budget; the pre-built index works in one call. `scripts/normalize-posts.py` keeps all frontmatter on the canonical shape.
- **Auto-walk keys** (`auto:t<N>`, `auto:s<N>`, `auto:i<N>`) are computed by a deterministic DOM walk performed by **both** the editor and the runtime (`page-overrides.js`). They're stable across content edits but shift if the static markup's element structure changes. Hand-tag a critical region with `data-editable="something-stable"` if you want a key that survives layout refactors.
