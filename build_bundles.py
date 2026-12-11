#!/usr/bin/env python3
"""Parse the Community Center bundles ("Узелки") page into data/bundles.json.

Structure: each bundle is its own <table class="wikitable"> whose header <th>
has an id (the bundle name).

- required items are rows with a "nametemplate" (or, for a few bundles, a
  ".parent" overlay with the crop + a quality icon);
- the number of items you actually need = the count of Bundle_Slot.png icons;
- each item keeps a link to its wiki page (resolved to a local pageid).
"""
import html as html_mod
import json
import os
import re
import urllib.parse

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
OUT_JSON = os.path.join(DATA_DIR, "bundles.json")

HEAD_RE = re.compile(r"<h([23])[^>]*>(.*?)</h\1>", re.S)
BLOCK_RE = re.compile(r"<h([23])[^>]*>.*?</h\1>|<table\b.*?</table>", re.S)
IMG_RE = re.compile(r'<img[^>]+?src="([^"]+)"', re.IGNORECASE)
LINK_RE = re.compile(r'<a\b[^>]*?href="([^"]+)"[^>]*>([^<]+)</a>')
TAG_RE = re.compile(r"<[^>]+>")

SKIP_PREFIXES = ("Файл:", "File:", "Категория:", "Category:", "Служебная:", "Special:")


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


def item_link(cell):
    """Last wiki link in a cell that points to a real page (not a File:)."""
    for href, name in reversed(LINK_RE.findall(cell)):
        target = urllib.parse.unquote(href[1:] if href.startswith("/") else href)
        if target.startswith(SKIP_PREFIXES):
            continue
        return target, html_mod.unescape(name).strip()
    return None, None


def item_of(cell, images, title2id, redirects):
    target, name = item_link(cell)
    if not name:
        return None
    img = None
    m = IMG_RE.search(cell)
    if m:
        img = images.get(norm_url(m.group(1)))
    return {"name": name, "img": img, "pid": resolve_title(target, title2id, redirects)}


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


def items_from_overlay(block, images, title2id, redirects):
    """Items rendered as .parent overlays (crop + quality icon)."""
    items = []
    for chunk in re.split(r'class="parent"', block)[1:]:
        im = re.search(r'class="backimage".*?<img[^>]+?src="([^"]+)"', chunk[:1000], re.S)
        lm = re.search(r'<a\b[^>]*?href="([^"]+)"[^>]*>([^<]+)</a>', chunk)
        if not lm:
            continue
        target = urllib.parse.unquote(lm.group(1).lstrip("/"))
        if target.startswith(SKIP_PREFIXES):
            continue
        name = html_mod.unescape(lm.group(2)).strip()
        img = images.get(norm_url(im.group(1))) if im else None
        items.append({"name": name, "img": img, "pid": resolve_title(target, title2id, redirects)})
    return items


SKIP_ROOMS = {"Ассортимент странствующей торговки", "История"}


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

    rooms = []
    room = None
    for m in BLOCK_RE.finditer(html):
        block = m.group(0)
        if block.startswith("<h"):
            title = text_of(HEAD_RE.search(block).group(2))
            if title in SKIP_ROOMS:
                room = None
                continue
            room = {"name": title, "bundles": []}
            rooms.append(room)
            continue
        if room is None:
            continue
        header = re.search(r'<th[^>]*\bid="[^"]*"[^>]*>(.*?)</th>', block, re.S)
        if not header:
            continue  # not a bundle table
        need = block.count("Bundle_Slot.png")  # number of items required
        items = []
        for row in re.findall(r"<tr\b.*?</tr>", block, re.S):
            if "Награда" in text_of(row):
                continue  # reward row, not a required item
            cell = next((c for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)
                         if "nametemplate" in c), None)
            if cell is not None:
                item = item_of(cell, images, title2id, redirects)
                if item:
                    items.append(item)
        name = text_of(header.group(1))
        if not items and room["name"] == "Сейф":
            items = [{"name": name, "img": find_by_suffix(images, "18px-Gold.png"), "pid": None}]
        need = need or len(items)
        need = min(need, len(items)) or len(items)
        room["bundles"].append({"name": name, "need": need, "items": items})

    # Merge duplicate room sections and drop empties.
    merged = {}
    order = []
    for r in rooms:
        if r["name"] not in merged:
            merged[r["name"]] = {"name": r["name"], "bundles": []}
            order.append(r["name"])
        for b in r["bundles"]:
            if b["items"]:
                b["need"] = min(b.get("need", len(b["items"])), len(b["items"]))
                merged[r["name"]]["bundles"].append(b)

    # Tables with nested per-item tables are truncated by the simple block
    # regex above; retry them with a balanced parse + overlay item layout.
    present = {b["name"] for r in merged.values() for b in r["bundles"]}
    h3s = [(m.start(), text_of(m.group(1)))
           for m in re.finditer(r"<h3[^>]*>(.*?)</h3>", html, re.S)]
    for m in re.finditer(r'<th[^>]*\bid="[^"]*"[^>]*>(.*?)</th>', html, re.S):
        name = text_of(m.group(1))
        if name in present:
            continue
        block = enclosing_table(html, m.start())
        need = block.count("Bundle_Slot.png")
        if not need:
            continue
        items = items_from_overlay(block, images, title2id, redirects)
        if not items or len(items) < need:
            continue  # can't parse reliably -> leave it out
        room_name = next((t for p, t in reversed(h3s) if p < m.start()), None)
        if room_name not in merged:
            continue
        merged[room_name]["bundles"].append({"name": name, "need": need, "items": items})
        present.add(name)

    out_rooms = [merged[n] for n in order if merged[n]["bundles"]]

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
