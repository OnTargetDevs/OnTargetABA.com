"""Render selected assets/og/*.svg cards to 1200x630 PNGs (Facebook does not render SVG og:image).

Run locally after an SVG card's text changes: python scripts/render-og-png.py home about ...
Needs Playwright with Chromium (not available in the Pages build, so the PNGs are committed).
"""
import base64
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OG = ROOT / "assets" / "og"
FONTS = ROOT / "assets" / "fonts"
DEFAULT = ["home", "about", "autism-testing", "contact", "locations", "our-services"]

PAGE = """<!doctype html><html><head><style>
@font-face {{ font-family: 'Plus Jakarta Sans'; font-weight: 400 800; src: url('{jakarta}') format('woff2'); }}
@font-face {{ font-family: 'Fraunces'; font-weight: 400 800; src: url('{fraunces}') format('woff2'); }}
html, body {{ margin: 0; padding: 0; width: 1200px; height: 630px; overflow: hidden; }}
svg {{ display: block; }}
</style></head><body>{svg}</body></html>"""


def font_uri(name: str) -> str:
    return "data:font/woff2;base64," + base64.b64encode((FONTS / name).read_bytes()).decode()


def main() -> int:
    names = sys.argv[1:] or DEFAULT
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1200, "height": 630})
        for name in names:
            svg_path = OG / f"{name}.svg"
            svg = svg_path.read_text(encoding="utf-8")
            svg = svg[svg.index("<svg"):]
            page.set_content(PAGE.format(
                jakarta=font_uri("plus-jakarta-sans-600.woff2"),
                fraunces=font_uri("fraunces-600.woff2"),
                svg=svg,
            ))
            page.evaluate("document.fonts.ready")
            loaded = page.evaluate("[...document.fonts].filter(f => f.status === 'loaded').length")
            if loaded < 2:
                raise SystemExit(f"render-og-png: fonts not loaded for {name} ({loaded}/2)")
            out = OG / f"{name}.png"
            page.screenshot(path=str(out), clip={"x": 0, "y": 0, "width": 1200, "height": 630})
            print(f"  + {out.relative_to(ROOT)}")
        browser.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
