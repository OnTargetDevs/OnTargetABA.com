"""Write the translated pages (/es/, /ar/, ...) from the finished English pages, and pair them with hreflang.

Runs in build.sh after optimize-pages.py, so a translated page always has the English page's current
markup. The words come from scripts/i18n/<code>.json, {English text: translation}; inline tags inside a
sentence are kept as <gN>..</gN> and icons as <xN/>. English that has no translation stays English and is
listed in the build log. A language with "hold" in languages.json is not built and not in the picker.

Every wording change ships with its translations (CLAUDE.md, "Translations"). Run after the other build steps:

    python3 scripts/build-i18n.py --check     exit 1 if any language lacks wording (every preview build runs this)
    python3 scripts/build-i18n.py --missing   write the missing English to i18n-missing.json, ready to fill in
    python3 scripts/build-i18n.py --add FILE  put a filled-in file ({code: {English: translation}}) in place
    python3 scripts/build-i18n.py --prune     drop wording no page uses any more
    python3 scripts/build-i18n.py             build every language
"""
from __future__ import annotations

import copy
import json
import os
import re
import sys
from pathlib import Path

from bs4 import BeautifulSoup, Comment, NavigableString, Tag

ROOT = Path(__file__).resolve().parent.parent
I18N = ROOT / "scripts" / "i18n"
SITE = (os.environ.get("SITE_DOMAIN") or "https://ontargetaba.com").rstrip("/")
INLINE = {"a", "b", "strong", "em", "i", "span", "br", "small", "sup", "sub", "u", "abbr", "mark", "time",
          "svg", "img", "wbr", "cite", "q"}
SKIP = {"script", "style", "noscript", "template", "svg", "iframe"}
ATTRS = ("alt", "aria-label", "title", "placeholder", "data-mobile-cta-label", "data-cta-label")
METAS = {"description", "og:title", "og:description", "twitter:title", "twitter:description",
         "og:image:alt", "twitter:image:alt"}
HAS_WORD = re.compile(r"[A-Za-z]{2}")
MARK = re.compile(r"<(/?)([gx])(\d+)(/?)>")


def config() -> tuple[list[str], list[dict]]:
    cfg = json.loads((I18N / "languages.json").read_text(encoding="utf-8"))
    return cfg["pages"], [l for l in cfg["languages"] if not l.get("hold")]


def load_words(code: str) -> dict[str, str]:
    return json.loads((I18N / f"{code}.json").read_text(encoding="utf-8"))


def save_words(code: str, words: dict[str, str]) -> None:
    (I18N / f"{code}.json").write_text(json.dumps(words, ensure_ascii=False, indent=0) + "\n", encoding="utf-8", newline="\n")


def bad_words(code: str, words: dict[str, str]) -> list[str]:
    """Translations that would break a page or change a fact: different tags, or different numbers."""
    out = []
    for en, t in words.items():
        if not isinstance(t, str) or not t.strip():
            out.append(f"{code}: empty: {en[:90]}")
        elif sorted(m.group(0) for m in MARK.finditer(en)) != sorted(m.group(0) for m in MARK.finditer(t)):
            out.append(f"{code}: tags differ: {en[:90]}")
        elif sorted(re.findall(r"\d+", MARK.sub("", en))) != sorted(re.findall(r"\d+", MARK.sub("", t))):
            out.append(f"{code}: numbers differ: {en[:90]}")
    return out


def picker_problems(langs: list[dict]) -> list[str]:
    """The picker in header.js must list exactly the published languages."""
    js = (ROOT / "assets" / "js" / "header.js").read_text(encoding="utf-8")
    listed = re.findall(r"^\s*\['([a-z]+)', '([A-Za-z-]+)', '([^']+)'", js, re.M)
    want = [(l["code"], l["tag"], l["name"]) for l in langs]
    return [] if listed == want else [f"header.js LANGS and languages.json differ: {sorted(set(listed) ^ set(want))}"]


def _own_text(el: Tag) -> bool:
    return any(isinstance(c, NavigableString) and not isinstance(c, Comment) and HAS_WORD.search(c)
               for c in el.children)


def _is_sentence(el: Tag) -> bool:
    """The element's text and inline children read as one run, so they are translated together."""
    return _own_text(el) and all(
        isinstance(c, NavigableString) or (c.name in INLINE and all(
            d.name in INLINE or d.find_parent("svg") for d in c.find_all(True))) for c in el.children)


def encode(el: Tag) -> tuple[str, list[Tag]]:
    tags: list[Tag] = []

    def walk(node: Tag) -> str:
        out = ""
        for c in node.children:
            if isinstance(c, Comment):
                continue
            if isinstance(c, NavigableString):
                out += re.sub(r"\s+", " ", str(c))
                continue
            i = len(tags)
            tags.append(c)
            if c.name in ("svg", "img", "br", "wbr") or not HAS_WORD.search(c.get_text()):
                out += f"<x{i}/>"
            else:
                out += f"<g{i}>{walk(c)}</g{i}>"
        return out
    return walk(el).strip(), tags


def segments(soup: BeautifulSoup):
    """Every translatable piece: (attribute name, "html" or "text"; the node; its English key)."""
    done: set[int] = set()
    for el in list(soup.find_all(True)):
        if el.name in SKIP or any(p.name in SKIP for p in el.parents):
            continue
        for a in ATTRS:
            v = (el.get(a) or "").strip()
            if HAS_WORD.search(v):
                yield a, el, v
        if any(id(p) in done for p in el.parents):
            continue
        if _is_sentence(el):
            done.add(id(el))
            yield "html", el, encode(el)[0]
        elif _own_text(el):
            for c in list(el.children):
                if isinstance(c, NavigableString) and not isinstance(c, Comment) and HAS_WORD.search(c):
                    yield "text", c, re.sub(r"\s+", " ", str(c)).strip()
    for m in soup.find_all("meta"):
        v = (m.get("content") or "").strip()
        if (m.get("name") or m.get("property") or "") in METAS and HAS_WORD.search(v):
            yield "content", m, v


def fill(el: Tag, text: str, tags: list[Tag]) -> None:
    """Put a translated sentence into el, reusing the English page's own inline tags."""
    parts = [copy.copy(t) for t in tags]
    stack, pos = [el], 0
    el.clear()
    for m in MARK.finditer(text):
        if m.start() > pos:
            stack[-1].append(NavigableString(text[pos:m.start()]))
        pos = m.end()
        closing, kind, i = m.group(1), m.group(2), int(m.group(3))
        if closing:
            stack.pop()
        elif kind == "x":
            stack[-1].append(parts[i])
        else:
            parts[i].clear()
            stack[-1].append(parts[i])
            stack.append(parts[i])
    if pos < len(text):
        stack[-1].append(NavigableString(text[pos:]))


def page_path(page: str, code: str = "") -> str:
    base = f"/{code}/" if code else "/"
    return base if page == "index" else base + page


def alternates(page: str, langs: list[dict]) -> list[tuple[str, str]]:
    en = SITE + ("" if page == "index" else page_path(page))
    return ([("en", en)] + [(l["tag"], SITE + page_path(page, l["code"])) for l in langs] + [("x-default", en)])


def set_hreflang(html: str, page: str, langs: list[dict]) -> str:
    """Replace the page's hreflang links with the full set. Works on the raw text, so English pages keep every byte else."""
    html = re.sub(r'[ \t]*<link\b[^>]*\bhreflang="[^"]*"[^>]*>\r?\n?', "", html)
    links = "".join(f'<link rel="alternate" hreflang="{t}" href="{u}" />\n' for t, u in alternates(page, langs))
    out, n = re.subn(r'(<link\b[^>]*\brel="canonical"[^>]*>\r?\n?)', lambda m: m.group(1).rstrip("\r\n") + "\n" + links,
                     html, count=1)
    if n != 1:
        raise SystemExit(f"build-i18n: no canonical link on {page}")
    return out


def localize_url(url: str, pages: set[str], code: str) -> str:
    """A site link: to the translated page when there is one; relative links become site-absolute."""
    if not url or re.match(r"^(?:[a-z][a-z0-9+.-]*:|//|#)", url, re.I):
        return url
    if not url.startswith("/"):
        url = "/" + re.sub(r"^\./", "", url)
    m = re.match(r"^/([^?#]*)(.*)$", url)
    slug = re.sub(r"(?:/index)?\.html$", "", m.group(1)).strip("/") or "index"
    return page_path(slug, code) + m.group(2) if slug in pages else url


# A street address or phone number inside right-to-left text keeps its own left-to-right order.
LTR_RUN = re.compile(r"\d+[A-Za-z]? (?:[NSEW]\.? )?[A-Z][A-Za-z.]+(?: [A-Z][A-Za-z.]+)*(?:, (?:Suite|Bldg|Building|Unit) [\w-]+)?"
                     r"(?:, [A-Z][A-Za-z. ]+, [A-Z]{2} \d{5})?|\(\d{3}\) \d{3}-\d{4}")


def isolate_ltr(soup: BeautifulSoup) -> None:
    for t in list(soup.body.find_all(string=LTR_RUN)):
        if isinstance(t, Comment) or any(p.name in SKIP or p.name == "bdi" for p in t.parents):
            continue
        parts, pos, s = [], 0, str(t)
        for m in LTR_RUN.finditer(s):
            bdi = soup.new_tag("bdi", dir="ltr")
            bdi.string = m.group(0)
            parts += [NavigableString(s[pos:m.start()]), bdi]
            pos = m.end()
        parts.append(NavigableString(s[pos:]))
        t.replace_with(*[p for p in parts if not isinstance(p, NavigableString) or p])


def translate_jsonld(node, plain: dict[str, str], tag: str):
    if isinstance(node, dict):
        out = {k: (v if k in ("@id", "@type", "@context", "url", "item", "sameAs", "telephone", "review")
                   else translate_jsonld(v, plain, tag)) for k, v in node.items()}
        if "inLanguage" in out:
            out["inLanguage"] = tag
        return out
    if isinstance(node, list):
        return [translate_jsonld(v, plain, tag) for v in node]
    return plain.get(re.sub(r"\s+", " ", node).strip(), node) if isinstance(node, str) else node


def add_ai_note(soup: BeautifulSoup, page: str, lang: dict) -> None:
    """One quiet line above the page content: translated by AI, with a link to the English page."""
    main = soup.find(id="main-content")
    if not main or not lang.get("ai_note"):
        return
    text, link = lang["ai_note"]
    box = soup.new_tag("div", attrs={"class": "ota-ai-note"})
    wrap = soup.new_tag("div", attrs={"class": "rd-wrap"})
    p = soup.new_tag("p")
    p.append(text + " ")
    a = soup.new_tag("a", href=page_path(page, ""), hreflang="en")
    a.string = link
    p.append(a)
    wrap.append(p)
    box.append(wrap)
    main.insert_before(box)


def build_page(html: str, page: str, lang: dict, words: dict[str, str], langs: list[dict],
               pages: set[str], missing: set[str]) -> str:
    code, tag = lang["code"], lang["tag"]
    soup = BeautifulSoup(set_hreflang(html, page, langs), "html.parser")
    root = soup.find("html")
    root["lang"] = tag
    if lang.get("dir"):
        root["dir"] = lang["dir"]
    for kind, node, key in list(segments(soup)):
        got = words.get(key)
        if got is None:
            missing.add(key)
            # Parent reviews are quoted as written: mark them as English for screen readers.
            if kind == "html":
                node["lang"] = "en"
                if lang.get("dir"):
                    node["dir"] = "ltr"
        elif kind == "html":
            fill(node, got, encode(node)[1])
        elif kind == "text":
            s = str(node)
            node.replace_with(NavigableString(s[:len(s) - len(s.lstrip())] + got + s[len(s.rstrip()):]))
        else:
            node[kind] = got
    for el in soup.find_all(True):
        if any(p.name == "svg" for p in el.parents):
            continue
        for a in ("href", "src", "poster", "action", "data-mobile-cta-href", "data-cta-href"):
            if el.get(a):
                el[a] = localize_url(el[a], pages if el.name == "a" or a == "data-cta-href" else set(), code)
        if el.get("srcset"):
            el["srcset"] = ", ".join(" ".join([localize_url(p.split()[0], set(), code)] + p.split()[1:])
                                     for p in el["srcset"].split(",") if p.strip())
    if lang.get("dir"):
        isolate_ltr(soup)
    add_ai_note(soup, page, lang)
    url = SITE + page_path(page, code)
    canon = soup.find("link", rel="canonical")
    canon["href"] = url
    for m in soup.find_all("meta", property="og:url"):
        m["content"] = url
    plain = {MARK.sub("", k).strip(): MARK.sub("", v).strip() for k, v in words.items()}
    for s in soup.find_all("script", type="application/ld+json"):
        s.string = json.dumps(translate_jsonld(json.loads(s.string), plain, tag), ensure_ascii=False).replace("</", "<\\/")
    data = soup.find("script", id="ota-header-data")
    if data and data.string:
        d = json.loads(data.string)
        cta = (d.get("cta") or {}).get("primary") or {}
        if cta:
            cta["label"] = words.get(cta.get("label", ""), cta.get("label", ""))
            cta["href"] = localize_url(cta.get("href", ""), pages, code)
        d["callLabel"] = words.get("Call", "Call")
        data.string = json.dumps(d, ensure_ascii=False).replace("</", "<\\/")
    css = soup.new_tag("link", rel="stylesheet", href="/assets/css/i18n.css")
    soup.head.append(css)
    return str(soup)


def dead_buttons(soup: BeautifulSoup) -> list[str]:
    """Button targets of a finished page that lead nowhere: relative, no such page, or no such place on the page."""
    dead = []
    for el in soup.select("a.btn[href], [data-cta-href], [data-mobile-cta-href]"):
        for a in ("href", "data-cta-href", "data-mobile-cta-href"):
            url = el.get(a) or ""
            path = re.split(r"[?#]", url)[0].strip("/")
            if not url or re.match(r"^(?:[a-z][a-z0-9+.-]*:|//)", url, re.I):
                continue
            if url.startswith("#"):
                ok = url == "#" or soup.find(id=url[1:]) is not None
            else:
                ok = url.startswith("/") and any((ROOT / f).is_file() for f in (
                    path or "index.html", f"{path}.html", f"{path}/index.html"))
            if not ok:
                dead.append(f"{a}={url}")
    return dead


def main() -> int:
    args = sys.argv[1:]
    mode = args[0] if args else ""
    if mode not in ("", "--check", "--missing", "--add", "--prune") or (mode == "--add") != (len(args) == 2):
        print(__doc__)
        return 2
    pages, langs = config()
    if mode == "--add":
        for code, new in json.loads(Path(args[1]).read_text(encoding="utf-8")).items():
            problems = bad_words(code, new)
            if problems:
                print("\n".join(problems))
                return 1
            save_words(code, {**load_words(code), **new})
            print(f"  + {code}: {len(new)} added")
        return 0
    english = {p: (ROOT / f"{p}.html").read_text(encoding="utf-8-sig") for p in pages}
    used = {k for h in english.values() for _, _, k in segments(BeautifulSoup(h, "html.parser"))}
    kept = set(json.loads((I18N / "keep_english.json").read_text(encoding="utf-8")))
    todo: dict[str, dict[str, str]] = {}
    problems = picker_problems(langs)
    for lang in langs:
        code, words = lang["code"], load_words(lang["code"])
        gaps = sorted(used - kept - set(words))
        problems += bad_words(code, {k: v for k, v in words.items() if k in used})
        if gaps:
            todo[code] = dict.fromkeys(gaps, "")
        if mode == "--prune":
            save_words(code, {k: v for k, v in words.items() if k in used})
        if not mode:
            for page, html in english.items():
                dest = ROOT / code / f"{page}.html"
                dest.parent.mkdir(exist_ok=True)
                dest.write_text(build_page(html, page, lang, words, langs, set(pages), set()),
                                encoding="utf-8", newline="\n")
        print(f"  {'+' if not gaps else '!'} /{code}/: {len(pages)} pages, {len(gaps)} pieces still in English")
        for g in gaps[:5]:
            print(f"      {g[:140]}")
    if not mode:
        for page, html in english.items():
            (ROOT / f"{page}.html").write_text(set_hreflang(html, page, langs), encoding="utf-8", newline="\n")
    if mode == "--missing":
        out = ROOT.parent / "i18n-missing.json"
        out.write_text(json.dumps(todo, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        print(f"  wrote {out}")
    if not mode:
        for lang in langs:
            for page in pages:
                built = (ROOT / lang["code"] / f"{page}.html").read_text(encoding="utf-8")
                problems += [f"dead button on /{lang['code']}/{page}: {d}"
                             for d in dead_buttons(BeautifulSoup(built, "html.parser"))]
    for p in problems:
        print(f"  ! {p}")
    # Like the translation check: a preview goes red, main never blocks an /admin edit.
    if not mode and any(p.startswith("dead button") for p in problems) and os.environ.get("CF_PAGES_BRANCH") != "main":
        return 1
    if mode == "--check" and (todo or problems):
        print("\nThis change adds or changes English wording that is not translated yet (or breaks a translation).\n"
              "Translate it into every language in the same change: see \"Translations\" in CLAUDE.md.")
        return 1
    print(f"  i18n: {len(langs)} languages x {len(pages)} pages")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
