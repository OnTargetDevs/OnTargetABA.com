# Site-wide mobile performance, 2026-12-07 (PR #135)

Lighthouse 12.8, mobile, the settings in `.lighthouserc.json` (simulated
throttling, 390x844 @3x, 4x CPU), 3 runs per page, median. Production
(`ontargetaba.pages.dev`) and the branch preview measured back to back from
the same laptop.

## What cost FCP / LCP besides gtag

| Cause | Evidence | Fix |
|---|---|---|
| One `@font-face` per weight over byte-identical variable-font copies | Every page fetched the same Jakarta file 2-4x and the same Fraunces file 1-3x (`plus-jakarta-sans-{400,600,700,800}`, `fraunces-{400,600,700}`), up to ~320 KB, two of them preloaded at High priority next to the LCP image | `app.css`: one rule per family, `font-weight: 400 800`, src the `-600` file. `selfhost-fonts.mjs` repoints other-weight preloads to `-600` and drops duplicates. Pages now load 2 font files (~95 KB) |
| Eager `<link rel="prefetch">` of `/contact.html`, `/our-services.html`, `/autism-testing.html`, `/locations.html` | Each answered with a redirect, so 8 extra documents (~70 KB) started before first paint and sat inside Lighthouse's FCP/LCP graph | `optimize-pages.py` emits speculation rules (`eagerness: moderate`, matches `/x` and `/x.html`): prefetch on hover/press |
| `app.js` scroll-reveal stamping | Read `getBoundingClientRect()` then wrote a class, per `.reveal` element, before first paint: a 100 ms task with a 76 ms forced layout plus one style pass per element (trace of `/`) | Read all positions, then write. Task is 16 ms |
| `will-change: opacity, transform` on every `.reveal` | Up to 76 permanent compositor layers per page | Removed; the transition still runs (Chrome promotes during it) |
| 201 KB RGBA PNG hero on `/employment-application`, `/job-application`, `/pre-intake-form` (their LCP element) | LCP 4.3-4.5 s | `optimize-images.py` manifest: 24 KB WebP with alpha, same 378x460 |
| Fonts served `max-age=0` | `_headers` had no fonts rule | `/assets/fonts/*` 30 days |

Checked and left alone: hero images are already WebP + `srcset`; the home hero
picks the 924w file at 3x DPR, which is correct. `filter: blur(80px)` blobs
cost GPU time in headless Chrome but removing them did not move first paint.
Unused CSS is under Lighthouse's threshold (app.css 14 KB br, tailwind.css
7 KB br).

## Results (median of 3)

| Page | Perf before → after | FCP s | LCP s | TBT ms | SI s |
|---|---|---|---|---|---|
| / | 79 → 85 | 0.97 → 0.93 | 2.45 → 2.28 | 762 → 518 | 1.71 → 1.34 |
| /employment-application | 72 → 85 | 1.56 → 1.53 | 4.31 → 2.76 | 504 → 439 | 2.09 → 1.58 |
| /gahanna-ohio | 77 → 84 | 2.14 → 1.93 | 3.64 → 2.61 | 434 → 456 | 2.49 → 2.16 |
| /insurance-aetna | 78 → 88 | 1.69 → 1.03 | 3.41 → 1.99 | 504 → 458 | 1.76 → 1.07 |
| /contact | 82 → 88 | 1.57 → 0.94 | 2.58 → 1.69 | 561 → 478 | 1.61 → 0.94 |
| /about | 82 → 85 | 1.68 → 0.95 | 2.90 → 2.14 | 492 → 552 | 1.70 → 2.23 |
| /early-intervention-autism-program | 79 → 85 | 1.83 → 1.06 | 3.40 → 1.87 | 452 → 570 | 1.83 → 1.31 |
| /bcba-jobs | 76 → 83 | 1.83 → 1.07 | 3.48 → 2.18 | 532 → 612 | 1.83 → 2.92 |

CLS 0 everywhere, before and after. TBT moves with gtag (below), not with
this change.

## Owner decisions (not changed here)

TBT is almost all Google tag. Median over 24 production runs: 526 ms of
blocking time from `googletagmanager.com`, 112 ms from everything else.
The one tag in `head-scripts.json` (`G-D3RBZZ5WPL` + `AW-354317910`) pulls
four gtag.js copies through linked destinations:

| Destination | Transfer | Main-thread time |
|---|---|---|
| G-D3RBZZ5WPL | 187 KB | 230 ms |
| AW-354317910 | 154 KB | 231 ms |
| G-7HQLM4FVWH (linked) | 164 KB | 206 ms |
| UA-191448360-1 (linked, Universal Analytics, shut down by Google in 2024) | 134 KB | 107 ms |

1. Remove `UA-191448360-1` (and `G-7HQLM4FVWH` if unused) from the Google
   tag's linked destinations in the Google tag / GA admin. No code change;
   about 300 KB and ~310 ms of main thread off every page.
2. Load gtag on first interaction instead of window `load`. Expected TBT
   ~100 ms instead of ~500 ms (+10-15 Perf). Cost: visits with no
   interaction are not counted, and the ads lane's 2026-10-20 note says a
   tap-time load can lose the Google click cookie.
3. Lighthouse also folds gtag into FCP/LCP whenever the window `load` event
   fires before the first paint is presented (Lighthouse counts every request
   started before the observed paint). That is why the same page swings
   between ~0.95 s and ~2 s FCP run to run. Only a later gtag start removes
   it.
