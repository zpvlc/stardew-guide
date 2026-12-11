#!/usr/bin/env python3
"""Download rendered HTML for every article via action=parse.

Redirects are not downloaded; instead their targets are resolved once and saved
to data/redirects.json so the app can resolve them offline.

Output:
  data/html/<pageid>.html      rendered content HTML per article
  data/html_meta.jsonl         one line per downloaded page (pageid,title,revid)
  data/redirects.json          {redirect_title: target_title}
"""
import json
import os
import sys
import time

from wiki_api import api_get

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
HTML_DIR = os.path.join(DATA_DIR, "html")
os.makedirs(HTML_DIR, exist_ok=True)

PAGES_JSONL = os.path.join(DATA_DIR, "pages.jsonl")
META_JSONL = os.path.join(DATA_DIR, "html_meta.jsonl")
REDIRECTS_JSON = os.path.join(DATA_DIR, "redirects.json")

REQUEST_DELAY = 0.25


def load_pages():
    pages = []
    with open(PAGES_JSONL, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                pages.append(json.loads(line))
    return pages


def resolve_redirects(titles):
    """Resolve redirect titles to their final targets in batches of 50."""
    mapping = {}
    for i in range(0, len(titles), 50):
        batch = titles[i:i + 50]
        data = api_get({"action": "query", "redirects": "1",
                        "titles": "|".join(batch)})
        query = data.get("query", {})
        for norm in query.get("normalized", []):
            pass  # normalized mapping handled by 'from' keys below
        for red in query.get("redirects", []):
            mapping[red["from"]] = red["to"]
        print(f"  resolved redirects {min(i + 50, len(titles))}/{len(titles)}")
        time.sleep(REQUEST_DELAY)
    return mapping


def load_done():
    done = set()
    if os.path.exists(META_JSONL):
        with open(META_JSONL, encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    done.add(json.loads(line)["pageid"])
    return done


def download_html(pages, limit=None):
    done = load_done()
    if done:
        print(f"resume: {len(done)} pages already downloaded")

    written = 0
    with open(META_JSONL, "a", encoding="utf-8") as meta:
        for page in pages:
            if page["redirect"] or page["pageid"] in done:
                continue
            data = api_get({
                "action": "parse",
                "page": page["title"],
                "prop": "text",
                "disableeditsection": "1",
                "disablelimitreport": "1",
                "disabletoc": "1",
            })
            parsed = data.get("parse")
            if not parsed or "text" not in parsed:
                print(f"  ! no content for {page['title']}: "
                      f"{data.get('error', {}).get('info', 'unknown')}")
                continue
            html = parsed["text"].get("*", "")
            with open(os.path.join(HTML_DIR, f"{page['pageid']}.html"),
                      "w", encoding="utf-8") as fh:
                fh.write(html)
            meta.write(json.dumps({
                "pageid": page["pageid"],
                "title": page["title"],
                "revid": parsed.get("revid"),
            }, ensure_ascii=False) + "\n")
            meta.flush()
            written += 1
            if written % 50 == 0:
                print(f"  html pages: {written}")
            if limit and written >= limit:
                print(f"reached limit of {limit}")
                return written
            time.sleep(REQUEST_DELAY)
    return written


def main():
    limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
    pages = load_pages()
    redirect_titles = [p["title"] for p in pages if p["redirect"]]
    print(f"{len(pages)} pages total, {len(redirect_titles)} redirects")

    if not os.path.exists(REDIRECTS_JSON):
        red = resolve_redirects(redirect_titles)
        with open(REDIRECTS_JSON, "w", encoding="utf-8") as fh:
            json.dump(red, fh, ensure_ascii=False, indent=0)
        print(f"saved {len(red)} redirect targets")
    else:
        print("redirects.json already present")

    n = download_html(pages, limit=limit)
    print(f"done: {n} new html pages written to {HTML_DIR}")


if __name__ == "__main__":
    main()
