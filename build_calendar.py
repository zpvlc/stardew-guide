#!/usr/bin/env python3
"""Build a structured calendar dataset (with images) from the season pages.

Produces data/calendar.json with, per season:
  - festivals  (day ranges + name + page + local image)
  - birthdays  (day + NPC + local portrait image)
  - other      (day ranges + text + linked page + image)
and a crop list per season (growth, harvests, prices, last planting day),
plus weekly recurring events (the traveling merchant).

Sources: rendered HTML of season pages (events + tables + images) and
data/images_map.json to turn remote image URLs into local file names.
"""
import html as html_mod
import json
import os
import re

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
HTML_DIR = os.path.join(DATA_DIR, "html")
OUT_JSON = os.path.join(DATA_DIR, "calendar.json")

SEASON_PAGES = [("spring", "Весна"), ("summer", "Лето"),
                ("fall", "Осень"), ("winter", "Зима")]
SEASON_LEN = 28
FIELD_RE = re.compile(r'data-sort-value="(-?[\d.,]+)"')
IMG_SRC_RE = re.compile(r'<img[^>]+?src="([^"]+)"', re.IGNORECASE)
SKIP_PREFIX = ("Файл:", "File:")


def load_pages():
    pages = {}
    with open(os.path.join(DATA_DIR, "pages.jsonl"), encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                rec = json.loads(line)
                pages[rec["title"]] = rec
    return pages


def norm_url(url):
    return "https:" + url if url.startswith("//") else url


def html_text(cell):
    return re.sub(r"\s+", " ", html_mod.unescape(re.sub(r"<[^>]+>", " ", cell))).strip()


def html_tables(html):
    html = re.sub(r"<style[^>]*>.*?</style>", "", html, flags=re.S)
    return re.findall(r"<table\b.*?</table>", html, re.S), html


def https_images(cell, images):
    for raw in IMG_SRC_RE.findall(cell):
        local = images.get(norm_url(raw))
        if local:
            return local
    return None


def link_title(cell):
    for href in re.findall(r'<a\b[^>]*?href="([^"]+)"', cell, re.IGNORECASE):
        if href.startswith("/"):
            title = html_mod.unescape(__import__("urllib.parse", fromlist=["unquote"]).unquote(href[1:]))
            title = title.replace("_", " ")
            if not title.startswith(SKIP_PREFIX) and ":" not in title:
                return title
    return None


def find_by_suffix(images, suffix):
    for url, local in images.items():
        if url.endswith(suffix):
            return local
    return None


YEAR_LINK_RE = re.compile(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]")


def parse_year2_notes(wikitext):
    """Seed names that the season page says are available from year 2."""
    names = []
    for m in re.finditer(r"[^\n]*второго года[^\n]*", wikitext):
        for target, label in YEAR_LINK_RE.findall(m.group(0)):
            name = (label or target).strip()
            if "емен" in name:
                names.append(name)
    return names


def parse_bookseller(pages, images):
    """Possible Bookseller visit days per season, from the Bookseller page."""
    day_map = {"Весна": "spring", "Лето": "summer", "Осень": "fall", "Зима": "winter"}
    page = pages.get("Продавец книг")
    out = {}
    if not page:
        return out, None
    html = pages_of(page["pageid"])
    tables, _ = html_tables(html)
    for table in tables:
        heads = [html_text(h) for h in re.findall(r"<th[^>]*>(.*?)</th>", table, re.S)]
        if not any("озможные дни" in h for h in heads):
            continue
        for row in re.findall(r"<tr\b.*?</tr>", table, re.S):
            tds = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)
            if len(tds) < 2:
                continue
            key = day_map.get(html_text(tds[0]).strip())
            if key:
                out[key] = [int(x) for x in re.findall(r"\d+", html_text(tds[1]))]
    return out, find_by_suffix(images, "Bookseller_Icon.png")


def pages_of(pageid):
    path = os.path.join(HTML_DIR, f"{pageid}.html")
    if not os.path.exists(path):
        return ""
    with open(path, encoding="utf-8") as fh:
        html = re.sub(r"<style[^>]*>.*?</style>", "", fh.read(), flags=re.S)
    return html


def page_icon(title, title2id, redirects, images):
    seen = set()
    while title in redirects and title not in seen:
        seen.add(title)
        title = redirects[title]
    pageid = title2id.get(title)
    if not pageid:
        return None
    html = pages_of(pageid)
    m = re.search(r'id="infoboxborder".*?<img[^>]+?src="([^"]+)"', html, re.S)
    if not m:
        m = IMG_SRC_RE.search(html)
    if not m:
        return None
    return images.get(norm_url(m.group(1)))


def parse_days(raw):
    nums = [int(x) for x in re.findall(r"\d+", raw)]
    if not nums:
        return [1, 1]
    return [nums[0], nums[-1]] if len(nums) > 1 else [nums[0], nums[0]]


KIND_BY_HEAD = {("День", "Название"): "festivals",
                ("День", "Событие"): "other",
                ("День", "Житель"): "birthdays"}


def parse_events(html, title2id, redirects, images):
    events = {"festivals": [], "other": [], "birthdays": []}
    tables, _ = html_tables(html)
    for table in tables:
        heads = [html_text(h) for h in re.findall(r"<th[^>]*>(.*?)</th>", table, re.S)]
        kind = KIND_BY_HEAD.get(tuple(heads[:2]))
        if not kind:
            continue
        for row in re.findall(r"<tr\b.*?</tr>", table, re.S):
            tds = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)
            if len(tds) < 2:
                continue
            raw = html_text(tds[0])
            text = html_text(tds[1])
            target = link_title(tds[1])
            img = https_images(tds[1], images)
            if kind == "birthdays":
                events["birthdays"].append({"day": parse_days(raw)[0], "raw": raw,
                                            "npc": text, "page": target, "img": img})
            elif kind == "festivals":
                # Use the in-game calendar flag icon for festivals.
                icon = find_by_suffix(images, "Calendar_Flag_Anim.gif")
                events["festivals"].append({"days": parse_days(raw), "raw": raw,
                                            "name": text, "page": target,
                                            "img": icon or img})
            else:
                icon = page_icon(target, title2id, redirects, images) if target else None
                events["other"].append({"days": parse_days(raw), "raw": raw,
                                        "text": text, "page": target,
                                        "img": icon or img})
    return events


def cell_value(cell):
    m = FIELD_RE.search(cell)
    if m:
        return m.group(1).replace(",", ".")
    return html_text(cell)


def first_int(text):
    m = re.search(r"\d+", text)
    return int(m.group(0)) if m else None


def parse_crops(html, images):
    crops = []
    tables, _ = html_tables(html)
    for table in tables:
        headers = [html_text(h) for h in re.findall(r"<th[^>]*>(.*?)</th>", table, re.S)]
        if not any("Культура" in h for h in headers):
            continue
        multi = any("Повторное" in h for h in headers)
        for row in re.findall(r"<tr\b.*?</tr>", table, re.S):
            if "<td" not in row:
                continue
            cells = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)
            if len(cells) < 5:
                continue
            links = re.findall(r"<a\b[^>]*>([^<]+)</a>", cells[0])
            name = html_mod.unescape(links[-1]).strip() if links else html_text(cells[0])
            growth = first_int(cell_value(cells[2]))
            if multi:
                regrow = first_int(cell_value(cells[3]))
                max_harvests = first_int(cell_value(cells[4]))
                sell = first_int(cell_value(cells[5]))
            else:
                regrow, max_harvests = None, first_int(cell_value(cells[3]))
                sell = first_int(cell_value(cells[4]))
            crop = {"name": name, "multi": multi, "growth_days": growth,
                    "regrow_days": regrow, "max_harvests": max_harvests,
                    "seed_price": first_int(cell_value(cells[1])), "sell_price": sell,
                    "img": https_images(cells[0], images),
                    "page": link_title(cells[0])}
            if growth:
                crop["last_plant_day"] = SEASON_LEN - growth + 1
            crops.append(crop)
    return crops


def main():
    pages = load_pages()
    with open(os.path.join(DATA_DIR, "images_map.json"), encoding="utf-8") as fh:
        images = json.load(fh)
    redirects = {}
    red_path = os.path.join(DATA_DIR, "redirects.json")
    if os.path.exists(red_path):
        with open(red_path, encoding="utf-8") as fh:
            redirects = json.load(fh)
    title2id = {t: r["pageid"] for t, r in pages.items()}

    result = {"seasons": {}, "weekly": [], "crops": {}}
    for key, title in SEASON_PAGES:
        page = pages.get(title)
        if not page:
            print(f"! missing page {title}")
            continue
        with open(os.path.join(HTML_DIR, f"{page['pageid']}.html"), encoding="utf-8") as fh:
            html = fh.read()
        events = parse_events(html, title2id, redirects, images)
        # The season pages list the Bookseller only in summer; drop that entry and
        # use the full per-season list from the Bookseller page instead.
        events["other"] = [o for o in events["other"] if o.get("page") != "Продавец книг"]
        crops = parse_crops(html, images)
        year2 = parse_year2_notes(page["wikitext"])
        for c in crops:
            stem = c["name"].lower()[:5]
            if stem and any(stem in s.lower() for s in year2):
                c["from_year"] = 2
        if key == "summer":
            events["other"].append({"days": [3, 3], "raw": "3", "year": 1,
                                    "text": "Землетрясение (ночь со 2 на 3), только 1-й год",
                                    "page": None, "img": None})
        result["seasons"][key] = {"name": title, "length": SEASON_LEN, **events}
        result["crops"][key] = crops
        print(f"{title}: {len(events['festivals'])} праздн., "
              f"{len(events['birthdays'])} д.р., {len(events['other'])} проч., "
              f"{len(crops)} культур ('со 2 года': {sum(1 for c in crops if c.get('from_year'))})")

    merchant_days = [d for d in range(1, SEASON_LEN + 1) if (d - 1) % 7 in (4, 6)]
    result["weekly"] = [{
        "name": "Странствующая торговка",
        "page": "Странствующая торговка",
        "weekdays": ["Пятница", "Воскресенье"],
        "days": merchant_days,
        "img": find_by_suffix(images, "Traveling_Cart_Icon.png")
               or page_icon("Странствующая торговка", title2id, redirects, images),
    }]

    bookseller_days, bookseller_img = parse_bookseller(pages, images)
    for key in result["seasons"]:
        result["seasons"][key]["bookseller"] = {
            "name": "Продавец книг",
            "page": "Продавец книг",
            "days": bookseller_days.get(key, []),
            "img": bookseller_img,
        }

    def resolve_id(title):
        if not title:
            return None
        seen = set()
        while title in redirects and title not in seen:
            seen.add(title)
            title = redirects[title]
        return title2id.get(title)

    for s in result["seasons"].values():
        for e in s["festivals"] + s["other"]:
            e["pageid"] = resolve_id(e.get("page"))
        for b in s["birthdays"]:
            b["pageid"] = resolve_id(b.get("page")) or resolve_id(b.get("npc"))
    for crops in result["crops"].values():
        for c in crops:
            c["pageid"] = resolve_id(c.get("page")) or resolve_id(c.get("name"))
    for w in result["weekly"]:
        w["pageid"] = resolve_id(w.get("page"))
    for s in result["seasons"].values():
        s["bookseller"]["pageid"] = resolve_id(s["bookseller"].get("page"))

    with open(OUT_JSON, "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=1)
    print(f"saved {OUT_JSON}")


if __name__ == "__main__":
    main()
