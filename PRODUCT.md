# Product

<!-- impeccable:product-schema 1 -->

Written 2026-12-02 for the beta site redesign. Sources: the repo's CLAUDE.md, docs/content_audit_2026-10-19.md, docs/wp_parity_2026-10-19.md, and Nate's request ("complete redesign with the new images, same kind of subtitles for SEO and design, amazing look, optimize mobile because half of our visits are mobile"). No interview was run; facts marked (inferred) come from the repo, not from a person.

## Platform

web

## Users

- Parents and caregivers of young children (mostly ages 2 to 7) with an autism diagnosis or a concern about development, in greater Cleveland and Columbus, Ohio, and the Salt Lake valley, Utah. They arrive from Google search, Google and Meta ads, and referrals. About half the visits are on phones (Nate, 2026-12-02), often in short gaps between other things.
- Their job: find out whether On Target ABA serves their area, takes their insurance, and can start soon, then call or fill in an intake form.
- Secondary: job seekers (RBTs, BCBAs), referral sources (pediatricians, schools) (inferred).

## Product Purpose

The marketing site for On Target ABA, a provider of ABA therapy (center-based, in-home, school-based, early intervention program) and autism diagnostic evaluations. Success is a parent who calls or submits the intake form, and a page Google ranks for local ABA and autism-testing searches.

## Positioning

A local ABA provider with its own centers in each city, BCBA-designed plans, in-house autism evaluations, short wait times, and an intake team that handles the insurance paperwork. Claims are limited to the audited facts in docs/content_audit_2026-10-19.md (timing promises softened to "short wait times"; no "no waitlist" outside the Google Ads landing pages).

## Operating Context

- Intake runs through HIPAA Jotforms embedded in iframes (`data-jotform-id` mounts in app.js). Form changes need Nate's approval.
- The site is static HTML on Cloudflare Pages; every branch gets a preview at `<branch>.ontargetaba.pages.dev`. /admin edits pages via PRs and keys text by a DOM walk, so large structural changes shift its auto-keys (inferred).
- Google Ads landing pages live in this repo but are on Joshua's keep-list and are not part of the redesign.

## Capabilities and Constraints

- Locations, phones, hours, ages: CLAUDE.md "Locations + phone numbers" plus the October rulings (Reynoldsburg replaced Worthington; Nela Park open; Airport "Early Learners" and "School Age"; Murray UT). Ages: 2 to 7, older children up to 12 considered case by case.
- Two states (Ohio, Utah). CareSource is written plainly as "CareSource".
- Real customer reviews only. No invented testimonials, stats, or outcomes.
- No puzzle-piece imagery.
- HTML entities for dashes, arrows and quotes in body text.

## Brand Commitments

- 2026 designer palette (deep teal #08424C, coral #F55050, teal #6CBCAF, yellow #F2C50C, blush #F4C0BD, cream #F7F5DA / #FBFAEA), applied through the AA-safe tokens in app.css.
- Display face stays Fraunces (Nate rejected a Bricolage Grotesque swap). Body face Plus Jakarta Sans.
- 2026 wordmark and bullseye; no other logo.
- The target-mark and blob hero treatments stay; the big yellow-sun hero device was rejected.

## Evidence on Hand

- Real photographs from the WordPress site: D:/Claude/ontargetaba-wp-export/media (shortlist in the redesign scratchpad).
- Real Google reviews already on the home page marquee (CLAUDE.md lists the reviewers).
- Do not name the founder on the site (Nate 2026-12-08). Clinical credit goes to the clinical team; named leaders come from meet-the-team.
- No outcome statistics, no case studies, no press: do not fabricate any.

## Product Principles

1. A parent on a phone can tell within one screen that we serve their city, take their insurance, and how to reach a person.
2. Every claim is one the company has confirmed.
3. Real people and real centers over stock imagery.
4. Calling is as easy as the form, on every page.

## Accessibility & Inclusion

WCAG 2.1 AA contrast (text tokens are AA-safe shades), 44 px touch targets, reduced-motion respected, every image with real alt text.
