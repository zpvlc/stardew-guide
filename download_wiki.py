#!/usr/bin/env python3
"""Download the Russian Stardew Valley Wiki (raw wikitext) via the MediaWiki API.

Only the Python standard library is used. Content is CC BY-NC-SA 3.0
(https://creativecommons.org/licenses/by-nc-sa/3.0/) - attribute the wiki.
"""
import argparse
import json
import os
import subprocess
import sys
import time
import urllib.parse

API = "https://ru.stardewvalleywiki.com/mediawiki/api.php"
UA = "StardewGuideBot/0.1 (personal offline non-commercial guide)"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)

PAGES_JSONL = os.path.join(DATA_DIR, "pages.jsonl")
SITEINFO_JSON = os.path.join(DATA_DIR, "siteinfo.json")

# Friendly pacing so we do not hammer the wiki.
REQUEST_DELAY = 0.25


def api_get(params, retries=6):
    """GET a MediaWiki API endpoint through curl and return parsed JSON.

    curl is used as the transport because Cloudflare serves urllib a JS
    challenge while allowing curl's TLS fingerprint.
    """
    query = dict(params)
    query["format"] = "json"
    query["formatversion"] = "1"
    url = API + "?" + urllib.parse.urlencode(query)
    last_err = None
    for attempt in range(retries):
        proc = subprocess.run(
            ["curl", "-sS", "--compressed", "-A", UA,
             "-H", "Accept: application/json", url],
            capture_output=True, text=True, timeout=90,
        )
        if proc.returncode == 0:
            try:
                return json.loads(proc.stdout)
            except json.JSONDecodeError as err:
                last_err = err
        else:
            last_err = RuntimeError(f"curl exit {proc.returncode}: {proc.stderr.strip()}")
        wait = min(2 ** attempt, 20)
        print(f"  ! request failed ({last_err}); retry in {wait}s", file=sys.stderr)
        time.sleep(wait)
    raise RuntimeError(f"request repeatedly failed: {last_err}")


def save_siteinfo():
    info = api_get({
        "action": "query",
        "meta": "siteinfo",
        "siprop": "general|statistics",
    })
    with open(SITEINFO_JSON, "w", encoding="utf-8") as fh:
        json.dump(info, fh, ensure_ascii=False, indent=2)
    stats = info["query"]["statistics"]
    print(f"site: {info['query']['general']['sitename']} "
          f"({stats['articles']} articles / {stats['pages']} pages)")
    return info


def load_done_titles():
    done = set()
    if os.path.exists(PAGES_JSONL):
        with open(PAGES_JSONL, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    done.add(json.loads(line)["title"])
    return done


def download_pages(namespace, limit=None):
    """Download raw wikitext of all pages in the given namespace, appending to JSONL."""
    done = load_done_titles()
    if done:
        print(f"resume: {len(done)} pages already downloaded")

    params = {
        "action": "query",
        "generator": "allpages",
        "gapnamespace": str(namespace),
        "gaplimit": "50",
        "prop": "revisions|info",
        "rvprop": "ids|timestamp|content",
        "rvslots": "main",
    }

    written = 0
    out = open(PAGES_JSONL, "a", encoding="utf-8")
    try:
        while True:
            data = api_get(params)
            pages = data.get("query", {}).get("pages", {})
            for page in pages.values():
                title = page["title"]
                if title in done:
                    continue
                revs = page.get("revisions") or [{}]
                slot = (revs[0].get("slots") or {}).get("main") or {}
                record = {
                    "pageid": page.get("pageid"),
                    "ns": page.get("ns"),
                    "title": title,
                    "redirect": "redirect" in page,
                    "length": page.get("length"),
                    "revid": revs[0].get("revid"),
                    "timestamp": revs[0].get("timestamp"),
                    "wikitext": slot.get("*", ""),
                }
                out.write(json.dumps(record, ensure_ascii=False) + "\n")
                done.add(title)
                written += 1
                if limit and written >= limit:
                    out.flush()
                    print(f"reached limit of {limit} pages")
                    return written
            out.flush()
            print(f"  downloaded {written} pages (total {len(done)})")

            cont = data.get("continue")
            if not cont:
                break
            params.update(cont)
            time.sleep(REQUEST_DELAY)
    finally:
        out.close()
    return written


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ns", type=int, default=0, help="namespace id (default 0 = articles)")
    ap.add_argument("--limit", type=int, default=None, help="max pages (smoke test)")
    args = ap.parse_args()

    if not os.path.exists(SITEINFO_JSON):
        save_siteinfo()

    print(f"downloading namespace {args.ns} ...")
    n = download_pages(args.ns, limit=args.limit)
    print(f"done: {n} new pages written to {PAGES_JSONL}")


if __name__ == "__main__":
    main()
