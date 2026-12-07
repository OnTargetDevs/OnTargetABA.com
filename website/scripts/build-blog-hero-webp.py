"""
Writes a 960 px wide WebP beside every blog post's hero image
(`<stem>-960.webp`), for build-blog-pages.py to serve as the hero and the
related-post thumbnails. The hero is the LCP element on every post; the
originals are 0.3-2.7 MB JPEG/PNG files up to 2560 px wide, shown at most
~400 CSS px wide on a phone and ~480 on desktop.

The WebPs are committed (Pillow may be missing in the Cloudflare build), so
the build only creates ones for new posts, and only when Pillow is there.
The original stays the og:image. Idempotent: an existing WebP is kept.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    Image = None

ROOT = Path(__file__).resolve().parent.parent
WIDTH = 960
QUALITY = 72


def webp_for(hero: str) -> Path | None:
    """Path of the WebP for a site-relative hero path, or None if it isn't a local raster image."""
    if not hero.startswith("/") or hero.lower().endswith((".svg", ".webp", ".gif")):
        return None
    src = ROOT / hero.lstrip("/")
    return src.with_name(f"{src.stem}-{WIDTH}.webp")


def main() -> int:
    posts = json.loads((ROOT / "assets/blog/index.json").read_text(encoding="utf-8"))
    if isinstance(posts, dict):
        posts = posts.get("posts", [])
    made = kept = skipped = 0
    for p in posts:
        hero = (p.get("hero_image") or "").strip()
        out = webp_for(hero)
        src = ROOT / hero.lstrip("/") if hero else None
        if out is None or src is None or not src.is_file():
            skipped += 1
            continue
        if out.exists():
            kept += 1
            continue
        if Image is None:
            skipped += 1
            continue
        with Image.open(src) as im:
            im.load()
            if im.mode in ("P", "LA") or (im.mode == "RGBA" and im.getchannel("A").getextrema()[0] < 255):
                im = im.convert("RGBA")
            else:
                im = im.convert("RGB")
            if im.width > WIDTH:
                im = im.resize((WIDTH, round(im.height * WIDTH / im.width)), Image.LANCZOS)
            im.save(out, "WEBP", quality=QUALITY, method=6)
        made += 1
    print(f"build-blog-hero-webp: {made} written, {kept} already there, {skipped} skipped"
          + ("" if Image else " (Pillow not installed)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
