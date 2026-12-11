#!/usr/bin/env python3
"""Download every image referenced by the rendered article HTML.

Images live on the English wiki (stardewvalleywiki.com). Each unique URL is
saved once under data/images/<hash>_<name> and recorded in data/images_map.json
({remote_url: local_filename}).

Run after download_html.py has produced data/html/*.html.
"""
import glob
import hashlib
import json
import os
import re
import subprocess
import time
import urllib.parse

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
HTML_DIR = os.path.join(DATA_DIR, "html")
IMG_DIR = os.path.join(DATA_DIR, "images")
MAP_JSON = os.path.join(DATA_DIR, "images_map.json")
os.makedirs(IMG_DIR, exist_ok=True)

UA = "StardewGuideBot/0.1 (personal offline non-commercial guide)"
REQUEST_DELAY = 0.1
IMG_RE = re.compile(r'<img[^>]+?src="([^"]+)"', re.IGNORECASE)
ALLOWED_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg"}


def collect_urls():
    urls = set()
    files = glob.glob(os.path.join(HTML_DIR, "*.html"))
    for i, path in enumerate(files):
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        for raw in IMG_RE.findall(text):
            url = raw
            if url.startswith("//"):
                url = "https:" + url
            if url.startswith("http://") or url.startswith("https://"):
                urls.add(url)
        if (i + 1) % 500 == 0:
            print(f"  scanned {i + 1}/{len(files)} html files, {len(urls)} urls")
    return urls


def local_name(url):
    path = urllib.parse.urlparse(url).path
    base = os.path.basename(urllib.parse.unquote(path))
    base = re.sub(r"[^A-Za-z0-9._-]", "_", base) or "image"
    ext = os.path.splitext(base)[1].lower()
    if ext not in ALLOWED_EXT:
        base += ".png"
    digest = hashlib.sha1(url.encode("utf-8")).hexdigest()[:12]
    return f"{digest}_{base}"


def download(url, dest, retries=4):
    for attempt in range(retries):
        try:
            proc = subprocess.run(
                ["curl", "-sS", "--compressed", "--fail",
                 "--connect-timeout", "15", "--max-time", "45",
                 "-A", UA, "-o", dest, url],
                capture_output=True, text=True, timeout=60,
            )
            ok = proc.returncode == 0
        except subprocess.TimeoutExpired:
            ok = False
        if ok and os.path.exists(dest) and os.path.getsize(dest) > 0:
            return True
        if os.path.exists(dest):
            os.remove(dest)
        time.sleep(min(2 ** attempt, 10))
    return False


def main():
    urls = collect_urls()
    print(f"unique image urls: {len(urls)}")
    mapping = {}
    downloaded = skipped = failed = 0
    for i, url in enumerate(sorted(urls), 1):
        name = local_name(url)
        dest = os.path.join(IMG_DIR, name)
        mapping[url] = name
        if os.path.exists(dest) and os.path.getsize(dest) > 0:
            skipped += 1
        elif download(url, dest):
            downloaded += 1
            time.sleep(REQUEST_DELAY)
        else:
            failed += 1
            mapping.pop(url, None)
            print(f"  ! failed: {url}")
        if i % 100 == 0:
            print(f"  {i}/{len(urls)} (new {downloaded}, cached {skipped}, failed {failed})")
    with open(MAP_JSON, "w", encoding="utf-8") as fh:
        json.dump(mapping, fh, ensure_ascii=False, indent=0)
    print(f"done: {downloaded} new, {skipped} cached, {failed} failed "
          f"-> {IMG_DIR}")


if __name__ == "__main__":
    main()
