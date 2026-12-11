#!/usr/bin/env python3
"""Turn the raw parsed HTML into a self-contained offline preview.

- rewrites image URLs to local files (data/images/)
- rewrites internal wiki links to local pages/<pageid>.html
- neutralises File:/Category:/Special: links
- wraps each article in a standalone HTML page with shared CSS

Output: preview/{index.html, style.css, pages/<pageid>.html}

Run after download_html.py and download_images.py.
"""
import glob
import html as html_mod
import json
import os
import re
import urllib.parse

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
HTML_DIR = os.path.join(DATA_DIR, "html")
PREVIEW_DIR = os.path.join(BASE_DIR, "preview")
PAGES_OUT = os.path.join(PREVIEW_DIR, "pages")
os.makedirs(PAGES_OUT, exist_ok=True)

IMG_RE = re.compile(r'(<img[^>]+?src=")([^"]+)(")', re.IGNORECASE)
STYLE_RE = re.compile(r"<style\b[^>]*>(.*?)</style>", re.IGNORECASE | re.DOTALL)
HREF_RE = re.compile(r'(<a\b[^>]*?href=")([^"]*)(")', re.IGNORECASE)
DEAD_ANCHOR_RE = re.compile(r'<a\b[^>]*href="#"[^>]*>(.*?)</a>', re.IGNORECASE | re.DOTALL)
JUNK_RE = re.compile(
    r'<link\b[^>]*rel="mw-deduplicated-inline-style"[^>]*>',
    re.IGNORECASE)
IMG_TAG_RE = re.compile(r"<img\b[^>]*>", re.IGNORECASE)

SKIP_PREFIXES = ("Файл:", "File:", "Категория:", "Category:",
                 "Служебная:", "Special:", "MediaWiki:", "Справка:", "Help:")


def load_json(path, default):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    return default


def load_meta():
    meta = {}
    with open(os.path.join(DATA_DIR, "html_meta.jsonl"), encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                rec = json.loads(line)
                meta[rec["pageid"]] = rec
    return meta


def build_title_index():
    title2id = {}
    with open(os.path.join(DATA_DIR, "pages.jsonl"), encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                rec = json.loads(line)
                if not rec["redirect"]:
                    title2id.setdefault(normalize_title(rec["title"]), rec["pageid"])
    return title2id


def normalize_title(title):
    """Wiki hrefs use underscores where page titles use spaces."""
    return title.replace("_", " ").replace("\u00a0", " ").strip()


def resolve_title(title, title2id, redirects):
    title = normalize_title(title)
    seen = set()
    while title in redirects and title not in seen:
        seen.add(title)
        title = normalize_title(redirects[title])
    return title2id.get(title)


def rewrite_links(html, title2id, redirects, valid, current):
    def repl(match):
        head, href, tail = match.group(1), match.group(2), match.group(3)
        if not href or href.startswith("http://") or href.startswith("https://") \
                or href.startswith("#") or href.startswith("mailto:"):
            return match.group(0)
        if href.startswith("//"):
            q = re.search(r"[?&]title=([^&#]+)", href)
            if not q:
                return match.group(0)
            href = "/" + q.group(1)
        if href.startswith("/"):
            target = urllib.parse.unquote(href[1:])
            anchor = ""
            if "#" in target:
                target, anchor = target.split("#", 1)
                anchor = "#" + anchor
            if target.startswith(SKIP_PREFIXES):
                return f'{head}#{tail}'
            pageid = resolve_title(target, title2id, redirects)
            if pageid and pageid in valid and pageid != current:
                return f'{head}{pageid}.html{anchor}{tail}'
            # Self-link with a section anchor -> keep as an in-page jump.
            if pageid == current and anchor:
                return f'{head}{anchor}{tail}'
            # Missing page (or self-link with no anchor) -> unlinked text.
            return f'{head}#{tail}'
        return match.group(0)
    return HREF_RE.sub(repl, html)


def unwrap_dead_anchors(html):
    """Drop <a href="#"> wrappers, keeping their inner content as plain text."""
    return DEAD_ANCHOR_RE.sub(lambda m: m.group(1), html)


def rewrite_images(html, images):
    def repl(match):
        url = match.group(2)
        normalized = "https:" + url if url.startswith("//") else url
        name = images.get(normalized)
        if name:
            return f'{match.group(1)}../images/{name}{match.group(3)}'
        return match.group(0)
    return IMG_RE.sub(repl, html)


def neutralize_file_links(html):
    """Turn <a href="#"> around images (former file links) into plain spans."""
    return html


PAGE_TEMPLATE = """<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} — Stardew Guide</title>
<link rel="icon" type="image/png" href="../favicon.png">
<link rel="stylesheet" href="../templatestyles.css">
<link rel="stylesheet" href="../style.css">
<script>window.SV_BASE = '../';</script>
<script src="../search-index.js" defer></script>
<script src="../search.js" defer></script>
<script src="../ui.js" defer></script>
</head>
<body>
<header class="topbar">
  <a class="brand" href="../index.html"><img class="logo" src="../logo.png" alt=""> Stardew Guide</a>
  <div class="searchbox">
    <svg class="search-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M15.5 14h-.79l-.28-.27a6.5 6.5 0 1 0-.7.7l.27.28v.79l5 4.99L20.49 19l-4.99-5zm-6 0A4.5 4.5 0 1 1 14 9.5 4.5 4.5 0 0 1 9.5 14z"/></svg>
    <input id="sv-q" class="md-field" type="search" placeholder="Поиск: предмет, житель, страница…" autocomplete="off">
    <div id="sv-results" class="results"></div>
  </div>
</header>
<main class="article">
<h1 class="pagetitle">{title}</h1>
{content}
</main>
<footer class="foot">Текст: Stardew Valley Wiki (ru) · CC BY-NC-SA 3.0 · спрайты © ConcernedApe</footer>
</body>
</html>
"""


def main():
    meta = load_meta()
    title2id = build_title_index()
    redirects = load_json(os.path.join(DATA_DIR, "redirects.json"), {})
    redirects = {normalize_title(k): v for k, v in redirects.items()}
    images = load_json(os.path.join(DATA_DIR, "images_map.json"), {})
    print(f"{len(meta)} pages, {len(title2id)} titles, {len(images)} images in map")

    entries = []
    template_styles = set()
    valid = {pid for pid in meta if os.path.exists(os.path.join(HTML_DIR, f"{pid}.html"))}

    def strip_styles(html):
        """Remove <style> blocks, keeping their content for templatestyles.css."""
        def repl(m):
            css = m.group(1).strip()
            if css:
                template_styles.add(css)
            return ""
        return STYLE_RE.sub(repl, html)

    for pageid, rec in meta.items():
        src = os.path.join(HTML_DIR, f"{pageid}.html")
        if not os.path.exists(src):
            continue
        with open(src, encoding="utf-8") as fh:
            content = fh.read()
        content = strip_styles(content)
        # First content image -> icon for the search index.
        icon = None
        m = IMG_RE.search(content)
        if m:
            url = "https:" + m.group(2) if m.group(2).startswith("//") else m.group(2)
            icon = images.get(url)
        content = rewrite_images(content, images)
        content = rewrite_links(content, title2id, redirects, valid, pageid)
        content = unwrap_dead_anchors(content)
        content = JUNK_RE.sub("", content)
        page = PAGE_TEMPLATE.format(title=html_mod.escape(rec["title"]), content=content)
        with open(os.path.join(PAGES_OUT, f"{pageid}.html"), "w", encoding="utf-8") as fh:
            fh.write(page)
        entries.append((rec["title"], pageid, icon))

    entries.sort(key=lambda x: x[0].lower())
    items = "\n".join(
        f'<li><a href="pages/{pid}.html">{html_mod.escape(t)}</a></li>'
        for t, pid, _ in entries
    )
    allpages = f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Все страницы — Stardew Guide</title>
<link rel="icon" type="image/png" href="favicon.png">
<link rel="stylesheet" href="style.css">
<script src="ui.js" defer></script>
</head>
<body>
<header class="topbar">
  <a class="brand" href="index.html"><img class="logo" src="logo.png" alt=""> Stardew Guide</a>
</header>
<main class="article">
<h1 class="pagetitle">Все страницы</h1>
<p><a href="index.html">📅 Календарь по дням</a></p>
<input id="q" class="search" type="search" placeholder="Поиск по названию…">
<ul id="list" class="pagelist">
{items}
</ul>
</main>
<footer class="foot">Текст: Stardew Valley Wiki (ru) · CC BY-NC-SA 3.0 · спрайты © ConcernedApe</footer>
<script>
const q = document.getElementById('q');
const items = [...document.querySelectorAll('#list li')];
q.addEventListener('input', () => {{
  const v = q.value.trim().toLowerCase();
  for (const li of items) li.style.display = li.textContent.toLowerCase().includes(v) ? '' : 'none';
}});
</script>
</body>
</html>
"""
    with open(os.path.join(PREVIEW_DIR, "all.html"), "w", encoding="utf-8") as fh:
        fh.write(allpages)

    # Shared styles recovered from MediaWiki TemplateStyles (kept out of each page).
    with open(os.path.join(PREVIEW_DIR, "templatestyles.css"), "w", encoding="utf-8") as fh:
        fh.write("/* Recovered from MediaWiki TemplateStyles (originally stripped from articles). */\n")
        fh.write("\n".join(sorted(template_styles)) + "\n")
    print(f"wrote templatestyles.css ({len(template_styles)} rule sets)")

    # Search index: title, pageid, icon (embedded in the home page).
    search = [{"t": t, "p": pid, "i": icon} for t, pid, icon in entries]
    with open(os.path.join(DATA_DIR, "search_index.json"), "w", encoding="utf-8") as fh:
        json.dump(search, fh, ensure_ascii=False)
    # Shared copy for the top-bar search on every page (cached across pages).
    with open(os.path.join(PREVIEW_DIR, "search-index.js"), "w", encoding="utf-8") as fh:
        fh.write("window.SV_SEARCH = " + json.dumps(search, ensure_ascii=False) + ";\n")
    print(f"wrote {len(entries)} pages + all.html + search_index.json + search-index.js to {PREVIEW_DIR}")


if __name__ == "__main__":
    main()
