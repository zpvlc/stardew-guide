#!/usr/bin/env python3
"""Parse the Community Center bundles ("Узелки") page into data/bundles.json.

Each bundle is a <table class="wikitable"> with a header <th id="...">. Items
come in two layouts: a "nametemplate" link to the item, and (for quality/
overlay bundles) a ".parent" div with the item icon + a quality badge. The
number of items actually required is the count of Bundle_Slot.png icons.
"""
import html as html_mod
import json
import os
import re
import urllib.parse

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
OUT_JSON = os.path.join(DATA_DIR, "bundles.json")

IMG_RE = re.compile(r'<img[^>]+?src="([^"]+)"', re.IGNORECASE)
LINK_RE = re.compile(r"<a\b([^>]*)>([^<]+)</a>")
HREF_RE = re.compile(r'href="([^"]+)"')
TITLE_RE = re.compile(r'title="([^"]+)"')
TAG_RE = re.compile(r"<[^>]+>")
HEADING_RE = re.compile(r"<h([23])[^>]*>(.*?)</h\1>", re.S)
HEADER_RE = re.compile(r'<th[^>]*\bid="[^"]*"[^>]*>(.*?)</th>', re.S)

SKIP_PREFIXES = ("Файл:", "File:", "Категория:", "Category:", "Служебная:", "Special:")
SKIP_ROOMS = {"Ассортимент странствующей торговки", "История"}


def text_of(html):
    return re.sub(r"\s+", " ", html_mod.unescape(TAG_RE.sub(" ", html))).strip()


def norm_url(url):
    return "https:" + url if url.startswith("//") else url


def normalize_title(title):
    return title.replace("_", " ").replace("\u00a0", " ").strip()


def find_by_suffix(images, suffix):
    for url, local in images.items():
        if url.endswith(suffix):
            return local
    return None


def load_images():
    with open(os.path.join(DATA_DIR, "images_map.json"), encoding="utf-8") as fh:
        return json.load(fh)


def load_title_index():
    title2id = {}
    with open(os.path.join(DATA_DIR, "pages.jsonl"), encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                rec = json.loads(line)
                if not rec["redirect"]:
                    title2id.setdefault(normalize_title(rec["title"]), rec["pageid"])
    with open(os.path.join(DATA_DIR, "redirects.json"), encoding="utf-8") as fh:
        redirects = {normalize_title(k): v for k, v in json.load(fh).items()}
    return title2id, redirects


def resolve_title(title, title2id, redirects):
    title = normalize_title(title)
    seen = set()
    while title in redirects and title not in seen:
        seen.add(title)
        title = normalize_title(redirects[title])
    return title2id.get(title)


def enclosing_table(html, pos):
    """Balanced <table> enclosing the given position (handles nested tables)."""
    start = html.rfind("<table", 0, pos)
    if start < 0:
        return ""
    depth = 0
    for m in re.finditer(r"</?table\b", html[start:]):
        depth += -1 if m.group(0).startswith("</") else 1
        if depth == 0:
            return html[start:start + m.end() + 1]
    return html[start:]


def first_link(text, title2id, redirects):
    """First link to a real page; prefer its title attribute (full name)."""
    for m in LINK_RE.finditer(text):
        attrs, label = m.group(1), m.group(2)
        hm = HREF_RE.search(attrs)
        if not hm:
            continue
        target = urllib.parse.unquote(hm.group(1).lstrip("/"))
        if target.startswith(SKIP_PREFIXES):
            continue
        tm = TITLE_RE.search(attrs)
        name = html_mod.unescape(tm.group(1) if tm else label).strip()
        return {"name": name, "pid": resolve_title(target, title2id, redirects)}
    return None


def nametemplate_items(block, images, title2id, redirects):
    """Items written as a nametemplate link (skips reward rows)."""
    out = []
    for m in re.finditer(r'class="nametemplate[^"]*"', block):
        rstart = block.rfind("<tr", 0, m.start())
        rend = block.find("</tr>", m.start())
        if rstart >= 0 and "Награда" in text_of(block[rstart:rend if rend > 0 else len(block)]):
            continue
        window = block[m.start():m.start() + 1500]
        item = first_link(window, title2id, redirects)
        if not item:
            continue
        im = IMG_RE.search(window)
        item["img"] = images.get(norm_url(im.group(1))) if im else None
        out.append((m.start(), item))
    return out


def overlay_items(block, images, title2id, redirects):
    """Items written as a .parent overlay (item icon + quality badge)."""
    out = []
    for m in re.finditer(r'class="parent"', block):
        chunk = block[m.start():m.start() + 1500]
        item = first_link(chunk, title2id, redirects)
        if not item:
            continue
        im = re.search(r'class="backimage".*?<img[^>]+?src="([^"]+)"', chunk, re.S) or IMG_RE.search(chunk)
        item["img"] = images.get(norm_url(im.group(1))) if im else None
        out.append((m.start(), item))
    return out


def items_of(block, images, title2id, redirects):
    collected = nametemplate_items(block, images, title2id, redirects) \
        + overlay_items(block, images, title2id, redirects)
    collected.sort(key=lambda x: x[0])
    # Keep every listed entry: bundles may legitimately repeat an item
    # (e.g. two stacks of Wood, brown + white eggs).
    return [item for _, item in collected]


def main():
    images = load_images()
    title2id, redirects = load_title_index()
    pages = {}
    with open(os.path.join(DATA_DIR, "pages.jsonl"), encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                rec = json.loads(line)
                pages[rec["title"]] = rec
    page = pages.get("Узелки")
    if not page:
        raise SystemExit("no Узелки page")
    with open(os.path.join(DATA_DIR, "html", f"{page['pageid']}.html"), encoding="utf-8") as fh:
        html = re.sub(r"<style[^>]*>.*?</style>", "", fh.read(), flags=re.S)

    headings = [(m.start(), text_of(m.group(2))) for m in HEADING_RE.finditer(html)]

    def room_for(pos):
        name = None
        for p, t in headings:
            if p < pos:
                name = t
            else:
                break
        return name

    merged = {}
    order = []
    for m in HEADER_RE.finditer(html):
        name = text_of(m.group(1))
        room = room_for(m.start())
        if room is None or room in SKIP_ROOMS:
            continue
        block = enclosing_table(html, m.start())
        need = block.count("Bundle_Slot.png")
        items = items_of(block, images, title2id, redirects)
        if not items and room == "Сейф":
            items = [{"name": name, "img": find_by_suffix(images, "18px-Gold.png"), "pid": None}]
        if not items:
            continue
        need = min(need or len(items), len(items)) or len(items)
        if room not in merged:
            merged[room] = {"name": room, "bundles": []}
            order.append(room)
        merged[room]["bundles"].append({"name": name, "need": need, "items": items})

    out_rooms = [merged[n] for n in order]

    with open(OUT_JSON, "w", encoding="utf-8") as fh:
        json.dump({"rooms": out_rooms}, fh, ensure_ascii=False, indent=1)

    total = 0
    for r in out_rooms:
        n = sum(len(b["items"]) for b in r["bundles"])
        total += n
        print(f"{r['name']}: {len(r['bundles'])} узелков, {n} предметов")
        for b in r["bundles"]:
            tag = f"нужно {b['need']} из {len(b['items'])}" if b["need"] < len(b["items"]) else "нужны все"
            linked = sum(1 for i in b["items"] if i.get("pid"))
            print(f"    - {b['name']}: {tag}, ссылок {linked}/{len(b['items'])}")
    print(f"saved {OUT_JSON}: {len(out_rooms)} помещений, {total} предметов")


if __name__ == "__main__":
    main()
