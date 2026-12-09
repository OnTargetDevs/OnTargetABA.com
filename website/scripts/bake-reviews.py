#!/usr/bin/env python3
"""Render assets/data/reviews.json into every page's reviews block (idempotent)."""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "assets" / "data" / "reviews.json"
START = "<!-- ota-reviews-start -->"
END = "<!-- ota-reviews-end -->"
BLOCK_RE = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)
CSS_TAG = '<link rel="stylesheet" href="/assets/css/reviews.css">'
JS_TAG = '<script src="/assets/js/reviews-rail.js" defer></script>'
STAR = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2l2.9 7 7.4.6-5.6 4.9 1.8 7.3L12 17.8 5.5 21.8l1.8-7.3L1.7 9.6 9.1 9z"/></svg>'
CHEVRON = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="{d}"/></svg>'


def esc(text):
    return html.escape(text, quote=False).replace("·", "&middot;")


def card(review):
    return (
        '      <article class="review-card ota-rv__card">\n'
        f'        <div class="review-stars" role="img" aria-label="5 out of 5 stars">{STAR * 5}</div>\n'
        f'        <p class="review-quote">&ldquo;{esc(review["quote"])}&rdquo;</p>\n'
        f'        <p class="review-meta review-source ota-rv__by">{esc(review["credit"])}</p>\n'
        "      </article>\n"
    )


def block(ids, reviews):
    cards = "".join(card(reviews[i]) for i in ids)
    return (
        f"{START}\n"
        '<div class="ota-rv" data-ota-reviews>\n'
        '    <div class="ota-rv__track" role="region" aria-label="Parent reviews, scroll sideways for more" tabindex="0">\n'
        f"{cards}"
        "    </div>\n"
        '    <div class="ota-rv__nav" hidden>\n'
        f'      <button type="button" class="ota-rv__btn" data-ota-rv-prev aria-label="Previous reviews">{CHEVRON.format(d="M15 18l-6-6 6-6")}</button>\n'
        f'      <button type="button" class="ota-rv__btn" data-ota-rv-next aria-label="Next reviews">{CHEVRON.format(d="M9 18l6-6-6-6")}</button>\n'
        "    </div>\n"
        "  </div>\n"
        f"{END}"
    )


def page_ids(name, own, data):
    skip = set(data.get("exclude", {}).get(name, []))
    return [i for i in dict.fromkeys(own + data["fill_order"] + list(data["reviews"])) if i not in skip]


def main():
    data = json.loads(DATA.read_text(encoding="utf-8"))
    reviews = data["reviews"]
    unknown = {i for ids in data["pages"].values() for i in ids} | set(data["fill_order"])
    unknown |= {i for ids in data.get("exclude", {}).values() for i in ids}
    unknown -= set(reviews)
    if unknown:
        sys.exit(f"bake-reviews: unknown review ids {sorted(unknown)}")
    changed = 0
    for name, own in data["pages"].items():
        path = ROOT / name
        if not path.exists():
            print(f"bake-reviews: skip missing {name}")
            continue
        with open(path, encoding="utf-8", newline="") as fh:
            src = fh.read()
        eol = "\r\n" if "\r\n" in src else "\n"
        blocks = len(BLOCK_RE.findall(src))
        if blocks == 0:
            print(f"bake-reviews: skip {name}, no {START} block yet")
            continue
        if blocks != 1:
            sys.exit(f"bake-reviews: {name} needs exactly one {START} ... {END} block")
        rendered = block(page_ids(name, own, data), reviews).replace("\n", eol)
        out = BLOCK_RE.sub(lambda _m: rendered, src)
        if "/assets/css/reviews.css" not in out:
            out = out.replace("</head>", f"{CSS_TAG}{eol}</head>", 1)
        if "/assets/js/reviews-rail.js" not in out:
            out = out.replace("</body>", f"{JS_TAG}{eol}</body>", 1)
        if out != src:
            with open(path, "w", encoding="utf-8", newline="") as fh:
                fh.write(out)
            changed += 1
    print(f"bake-reviews: {len(data['pages'])} pages, {changed} rewritten")


if __name__ == "__main__":
    main()
