#!/usr/bin/env python3
"""Parse the Community Center bundles ("Узелки") page into data/bundles.json.

Structure: each bundle is its own <table class="wikitable"> whose header <th>
has an id (the bundle name); required items are rows with a "nametemplate".
"""
import html as html_mod
import json
import os
import re

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
OUT_JSON = os.path.join(DATA_DIR, "bundles.json")

HEAD_RE = re.compile(r"<h([23])[^>]*>(.*?)</h\1>", re.S)
BLOCK_RE = re.compile(r"<h([23])[^>]*>.*?</h\1>|<table\b.*?</table>", re.S)
IMG_RE = re.compile(r'<img[^>]+?src="([^"]+)"', re.IGNORECASE)
TAG_RE = re.compile(r"<[^>]+>")


def text_of(html):
    return re.sub(r"\s+", " ", html_mod.unescape(TAG_RE.sub(" ", html))).strip()


def norm_url(url):
    return "https:" + url if url.startswith("//") else url


def find_by_suffix(images, suffix):
    for url, local in images.items():
        if url.endswith(suffix):
            return local
    return None


def load_images():
    with open(os.path.join(DATA_DIR, "images_map.json"), encoding="utf-8") as fh:
        return json.load(fh)


def item_of(cell, images):
    links = re.findall(r"<a\b[^>]*>([^<]+)</a>", cell)
    if not links:
        return None
    name = html_mod.unescape(links[-1]).strip()
    img = None
    m = IMG_RE.search(cell)
    if m:
        img = images.get(norm_url(m.group(1)))
    return {"name": name, "img": img}


SKIP_ROOMS = {"Ассортимент странствующей торговки", "История"}


def main():
    images = load_images()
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
        items = []
        for row in re.findall(r"<tr\b.*?</tr>", block, re.S):
            if "Награда" in text_of(row):
                continue  # reward row, not a required item
            for cell in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S):
                if "nametemplate" in cell:
                    item = item_of(cell, images)
                    if item:
                        items.append(item)
                    break
        name = text_of(header.group(1))
        if not items and room["name"] == "Сейф":
            items = [{"name": name, "img": find_by_suffix(images, "18px-Gold.png")}]
        room["bundles"].append({"name": name, "items": items})

    # Merge duplicate room sections and drop empties.
    merged = {}
    order = []
    for r in rooms:
        if r["name"] not in merged:
            merged[r["name"]] = {"name": r["name"], "bundles": []}
            order.append(r["name"])
        for b in r["bundles"]:
            if b["items"]:
                merged[r["name"]]["bundles"].append(b)
    out_rooms = [merged[n] for n in order if merged[n]["bundles"]]

    with open(OUT_JSON, "w", encoding="utf-8") as fh:
        json.dump({"rooms": out_rooms}, fh, ensure_ascii=False, indent=1)

    total = 0
    for r in out_rooms:
        n = sum(len(b["items"]) for b in r["bundles"])
        total += n
        print(f"{r['name']}: {len(r['bundles'])} узелков, {n} предметов")
        for b in r["bundles"][:1]:
            print(f"    напр.: {b['name']} -> {[i['name'] for i in b['items']]}")
    print(f"saved {OUT_JSON}: {len(out_rooms)} помещений, {total} предметов")


if __name__ == "__main__":
    main()
