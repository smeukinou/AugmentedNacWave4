#!/usr/bin/env python3
"""
Download helpers shared by the per-country logo fetchers (fetch_logos_de.py, fetch_logos_tr.py):
HTTP with retries, radio.de station details, Wikipedia page images, image download checks.
"""
import io
import json
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from PIL import Image

BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    )
}
API_HEADERS = {"User-Agent": "NAC-Radio-Logos/1.0 (https://github.com/smeukinou/AugmentedNacWave4)"}
RADIODE_API = "https://prod.radio-api.net/stations"

WIKI_LOCK = threading.Lock()  # Wikimedia rate-limits parallel clients: one request at a time


def http_get(url: str, headers: dict[str, str], timeout: int = 15) -> bytes:
    wiki = "wikimedia.org" in url or "wikipedia.org" in url
    for attempt in range(6):
        try:
            req = urllib.request.Request(url, headers=headers)
            if wiki:
                with WIKI_LOCK:
                    time.sleep(0.3)
                    with urllib.request.urlopen(req, timeout=timeout) as r:
                        return r.read()
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or attempt == 5:
                raise
            retry_after = e.headers.get("Retry-After", "")
            time.sleep(min(60, int(retry_after)) if retry_after.isdigit() else 2 ** (attempt + 1))
    raise RuntimeError("unreachable")


def radiode_station(station_id: str) -> dict | None:
    try:
        data = json.loads(http_get(f"{RADIODE_API}/details?stationIds={station_id}", BROWSER_HEADERS))
    except Exception:
        return None
    return data[0] if data else None


def radiode_logo(p: dict) -> str | None:
    for k in ("logo630x630", "logo300x300"):
        if p.get(k):
            return p[k]
    return None


def download_image(url: str, min_px: int = 96) -> tuple[bytes, str, int, int] | None:
    try:
        hdrs = API_HEADERS if "wikimedia.org" in url or "wikipedia.org" in url else BROWSER_HEADERS
        raw = http_get(url, hdrs)
        im = Image.open(io.BytesIO(raw))
        im.load()
    except Exception:
        return None
    if min(im.width, im.height) < min_px:
        return None
    ext = {"PNG": ".png", "JPEG": ".jpg", "WEBP": ".webp", "GIF": ".gif", "ICO": ".ico"}.get(im.format or "", ".png")
    return raw, ext, im.width, im.height


def wiki_image(title: str, lang: str = "de") -> str | None:
    """Page image (the logo in a station's infobox) of a Wikipedia article, as a 640 px thumbnail."""
    url = (
        f"https://{lang}.wikipedia.org/w/api.php?action=query&format=json&prop=pageimages"
        "&pithumbsize=640&pilicense=any&redirects=1&titles=" + urllib.parse.quote(title)
    )
    try:
        pages = json.loads(http_get(url, API_HEADERS))["query"]["pages"]
    except Exception:
        return None
    for p in pages.values():
        if p.get("thumbnail", {}).get("source"):
            return p["thumbnail"]["source"]
    return None
