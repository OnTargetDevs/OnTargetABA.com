# SEO + GEO audit, 2026-12-02

Read-only audit of both sites. Nothing on either site, in Cloudflare, or in any ad account was changed.

- **Live:** `https://ontargetaba.com/` (WordPress). This is what Google ranks today.
- **Beta:** `https://beta.ontargetaba.com/` (this repo, `website/`, Cloudflare Pages). It replaces the live site at the cutover.

Method: a full crawl of the 265 live sitemap URLs; a per-page read of the 68 beta HTML files from `origin/main`; a live-to-beta URL map; Cloudflare zone settings and 6 days of edge request logs (GraphQL `httpRequestsAdaptiveGroups`); and a handful of public searches. Each High finding below was re-checked by hand after the agents ran. Two agent claims did not survive that check; they are listed at the end, so nobody acts on them.

Raw data (session scratchpad, not committed): `seo_wp/pages.csv` (live, 265 rows), `seo_beta/pages.csv` (beta, 68 rows), `seo_beta/migration_map.csv` (live URL → beta coverage).

## Fix before the cutover (beta)

These are the items that would lose rankings on the day the DNS switches.

| # | Issue | Evidence | Fix |
|---|---|---|---|
| C1 | Every canonical, `og:url`, sitemap `<loc>` and the `robots.txt` Sitemap line names `beta.ontargetaba.com` | `website/scripts/inject-seo.py:23` reads `SITE_DOMAIN` (default `https://ontargetaba.com`). The Pages build sets it to the beta host, and the deployed pages say `<link rel="canonical" href="https://beta.ontargetaba.com/...">` | Set `SITE_DOMAIN=https://ontargetaba.com` on the **production** Pages environment, rebuild, and spot-check 5 canonicals before the switch. Safe today only because beta carries `X-Robots-Tag: noindex` |
| C2 | 27 live non-blog URLs have no file and no redirect on beta, so they 404 at the switch | No match in `website/` or `website/_redirects` (checked against `origin/main`): `/notice-of-privacy-practices`, `/nondiscrimination-notice`, `/autism-diagnosis`, `/autism-diagnosis-no-waitlist`, `/school-based-aba-therapy`, `/early-intervention`, `/aba-therapy-insurance`, `/aba-therapy-insurance-coverage`, `/rbt-jobs`, `/bcba-jobs`, `/locations/aba-therapy-in-ohio` + its city sub-pages, `/locations/aba-therapy-utah`. Full list: `migration_map.csv` | Add 301s in `_redirects`. The two legal notices must exist as pages; a 301 to the privacy policy is not enough for HIPAA/Section 1557 notices. The 222 blog posts are already covered by `/blog/:slug → /blog/posts/:slug` |
| C3 | `cleveland-aba-therapy/` has no `noindex` and no canonical | `grep` of `website/cleveland-aba-therapy/index.html`: neither tag. Only the host-wide beta header protects it, and `_headers:82` says to delete that header at the cutover. Every other ad landing page has `noindex` | Ad page, on Joshua's keep-list: needs his OK. Proposed: add `noindex` (matching the other landing pages) |
| C4 | No `llms.txt` on beta | Live serves `/llms.txt` (3,020 B); beta has none | Port it at the cutover with corrected NAP (see L1) |
| C5 | Blog post shell `blog/post.html`: generic title, no description, 2 H1s; per-post metadata is injected by JavaScript | 245 `/blog/posts/*` sitemap entries all serve the same shell | Bake each post's title, description and H1 into static HTML at build time. Google renders JS late and inconsistently, and most AI crawlers do not run it at all |

## GEO (AI answers)

| # | Issue | Evidence | Fix |
|---|---|---|---|
| G1 | PerplexityBot is mostly refused at the edge | Edge logs, 6 days: PerplexityBot 403 ×129 vs 200 ×34. GPTBot 403 ×20 vs 200/301 ×136. ClaudeBot, OAI-SearchBot and Googlebot: no 403s. Zone: AI-bot blocking **off**, verified bots **allowed**, "definitely automated" → managed challenge | Check in Security → Events which rule issues the PerplexityBot 403s, and whether those requests come from Perplexity's published IP ranges (impostors get the same UA). If they are genuine, add a skip rule for verified Perplexity traffic. Cloudflare change: needs the owner's OK |
| G2 | `ontargetaba-com.pages.dev` serves a full copy with no `noindex` | 200, no `X-Robots-Tag`; canonical points at `https://ontargetaba.com/`. The GEO agent saw it in results for Cleveland ABA queries | Add a host-scoped `X-Robots-Tag: noindex` block for `https://ontargetaba-com.pages.dev/*` in `_headers` (same pattern as `_headers:83`). `ontargetaba.pages.dev` already has one |
| G3 | No `FAQPage` JSON-LD on the FAQ page | 8 Q&As in plain HTML | Add it. Google no longer shows FAQ rich results, but the markup is still a clean, machine-readable Q&A source |
| G4 | No per-location business schema on the live city pages | `MedicalBusiness` on 4 live pages only; none on the 11 Ohio city pages or the Utah page | On beta, one `MedicalBusiness` per real center (address, geo, phone, hours). City pages without a center should get `areaServed` on the nearest center, not a fake address |
| G5 | Not seen in Columbus ABA searches | A few public searches: Cleveland queries show the site (or the `.pages.dev` copy); Columbus ABA queries did not | Content + local work (L2, M1). The sample is small: confirm in Search Console before acting |

## Local SEO

| # | Issue | Evidence | Fix |
|---|---|---|---|
| L1 | Beta Drive center named "Mayfield" in `llms.txt` | Live `/llms.txt` line 13: "Cleveland (Mayfield): 767 Beta Dr, Suite C, Mayfield, OH 44143". County auditor: parcel 831-14-004, tax district **Mayfield Village** | Use "Mayfield Village, OH 44143" everywhere the address appears (`llms.txt`, schema, footer, Google Business Profile) |
| L2 | Utah location page is thin | `/locations/aba-therapy-utah/`: 634 words, vs 1,400–1,900 on Ohio city pages | Expand with Salt Lake-specific content (center, insurers taken in Utah, what starting looks like) |
| L3 | Google Business Profile | NOT MEASURED (no login) | Check each center's GBP: primary category, NAP matching the site word for word, hours, review count and replies |

## On-page (live WordPress; carry the lessons into beta)

| # | Issue | Evidence | Fix |
|---|---|---|---|
| P1 | Homepage title is 21 characters, with no service or place | `On Target ABA Therapy` | ~55 chars naming ABA therapy, autism testing, Ohio and Utah. Check that beta's home title already does this |
| P2 | 117 of 265 pages have 2+ H1s | `pages.csv` `h1_count`. Mostly blog posts where the author used H1 for in-body headings | On beta, the post template should allow one H1 and turn body H1s into H2s |
| P3 | Duplicate pairs | `/aba-therapy-insurance/` = `/aba-therapy-insurance-coverage/` (same title, H1 and word count); two blog title pairs share titles | Fold into one page per topic; on beta, both 301 to `/insurance` (C2) |
| P4 | Long titles and descriptions | Live: 180/222 post titles over 60 chars, 11 descriptions over 160. Beta: 19 indexable titles over 65 chars; 4 location pages + contact have placeholder descriptions (`"On Target ABA"`, `"We"`) | Fix in beta's `SEO_PAGES` registry (`inject-seo.py`) rather than in WordPress |
| P5 | 15 beta content pages are orphans | e.g. `/columbus`, `/salt-lake-city`, `/cost-of-autism-evaluation`, `/aba-for-toddlers`: reachable only from the sitemap | Link them from `/our-services`, `/autism-testing` and the location pages |
| P6 | Utility pages in the beta sitemap | `/cookie-consent`, `/disclaimer`, `/icon-attribution`, `/pre-intake-form`, `/job-application`, `/employment-application` | Drop from `build-sitemap.py`; `noindex` them |

## Still open from the 10/19–10/20 audits

- "three states" wording on `careers.html`, `center-based-aba-therapy.html`, `locations.html` (we serve two).
- `become-an-rbt.html` pay range is out of date.
- 5 blog posts are newer on WordPress than on beta.
- Mobile performance 65, TBT 1,020 ms (third-party tags), deferred pending the ads decision.

## Agent claims that did not hold

- **"/contact/ returns 403 to Google."** The custom rule "Block Form Spam → managed challenge" challenges HTTP/1.x requests to `/contact/` and exempts `cf.client.bot` and Googlebot, so the crawler script was challenged, not Google. Confirm in Search Console's page indexing report if in doubt.
- **"The WAF 403s six AI crawlers."** That came from requests with spoofed user agents, and Googlebot's UA got the same 403 from the same machine. The real picture is G1.

## Not measured

Core Web Vitals (PageSpeed API rate-limited, 429), Search Console data, rendered-JS schema on live, GBP, backlinks.
