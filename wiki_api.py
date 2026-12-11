"""Shared helpers for talking to the Stardew Valley Wiki (ru) MediaWiki API.

curl is used as the HTTP transport because Cloudflare serves Python's urllib a
JS challenge while allowing curl's TLS fingerprint.
"""
import json
import subprocess
import time
import urllib.parse

API = "https://ru.stardewvalleywiki.com/mediawiki/api.php"
UA = "StardewGuideBot/0.1 (personal offline non-commercial guide)"


def api_get(params, retries=6, timeout=90):
    """GET the API and return parsed JSON (formatversion=1), with retries."""
    query = dict(params)
    query.setdefault("format", "json")
    query.setdefault("formatversion", "1")
    url = API + "?" + urllib.parse.urlencode(query)
    last_err = None
    for attempt in range(retries):
        proc = subprocess.run(
            ["curl", "-sS", "--compressed", "-A", UA,
             "-H", "Accept: application/json", url],
            capture_output=True, text=True, timeout=timeout,
        )
        if proc.returncode == 0:
            try:
                return json.loads(proc.stdout)
            except json.JSONDecodeError as err:
                last_err = err
        else:
            last_err = RuntimeError(f"curl exit {proc.returncode}: {proc.stderr.strip()}")
        wait = min(2 ** attempt, 20)
        print(f"  ! request failed ({last_err}); retry in {wait}s", flush=True)
        time.sleep(wait)
    raise RuntimeError(f"request repeatedly failed: {last_err}")
