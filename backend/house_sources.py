"""Pluggable housing data sources for the Berlin House Finder.

Primary live source: Apify (managed scraper Actors for ImmoScout24 / WG-Gesucht).
  - No official public API exists for ImmoScout24 / WG-Gesucht / Kleinanzeigen, and they
    require residential proxies + headless Chrome, so a managed provider (Apify) is the
    legal/practical way to get real listings. Set APIFY_TOKEN to activate.
Fallback: deterministic sample listings (clearly labelled in the UI) so the pipeline,
  scoring and email digest work end-to-end without a key.
"""
import os
import re
import logging
import asyncio
import requests

import sample_data as sd

logger = logging.getLogger("burokratix.house")

APIFY_BASE = "https://api.apify.com/v2"


def live_source_enabled() -> bool:
    return bool(os.environ.get("APIFY_TOKEN", "").strip())


def _num(val):
    if val is None:
        return None
    if isinstance(val, (int, float)):
        return float(val)
    m = re.search(r"[\d.,]+", str(val).replace(".", "").replace(",", "."))
    # the replace above is too aggressive for some formats; fall back to simple parse
    try:
        return float(re.sub(r"[^\d.]", "", str(val).replace(",", ".")) or 0) or None
    except Exception:
        return None


def _first(d: dict, keys):
    for k in keys:
        if k in d and d[k] not in (None, "", []):
            return d[k]
    return None


def _district_from(text: str) -> str:
    if not text:
        return "Berlin"
    for name in sd.DISTRICTS:
        if name.lower() in text.lower():
            return name
    return "Berlin"


def _normalize_apify_item(raw: dict) -> dict | None:
    title = _first(raw, ["title", "headline", "name", "subject"])
    if not title:
        return None
    price = _num(_first(raw, ["totalRent", "warmRent", "price", "coldRent", "baseRent", "rent", "amount"]))
    size = _num(_first(raw, ["livingSpace", "size", "area", "squareMeters", "sqm"]))
    rooms = _num(_first(raw, ["numberOfRooms", "rooms", "roomCount"])) or 1
    addr = _first(raw, ["district", "quarter", "address", "location", "city"]) or ""
    if isinstance(addr, dict):
        addr = " ".join(str(v) for v in addr.values() if isinstance(v, (str, int)))
    district = _district_from(str(addr))
    url = _first(raw, ["url", "link", "detailUrl", "href", "expose_url"]) or ""
    images = _first(raw, ["images", "pictures", "photos", "gallery"]) or []
    image = ""
    if isinstance(images, list) and images:
        image = images[0] if isinstance(images[0], str) else (images[0].get("url") or images[0].get("src") or "")
    image = image or _first(raw, ["image", "imageUrl", "thumbnail"]) or sd._IMAGES[0]
    source = _first(raw, ["platform", "source", "portal"]) or "ImmoScout24"

    if not price or not size:
        return None
    ppm = round(price / size, 2)
    return {
        "source": source, "title": str(title)[:120], "district": district,
        "rooms": int(rooms), "size_sqm": round(size, 0), "price": int(price),
        "price_per_sqm": ppm, "url": str(url), "image": str(image), "raw_address": str(addr)[:160],
    }


def _score_live(items):
    """Score live listings by price/m² vs district avg (fallback: batch median)."""
    if not items:
        return items
    ppms = sorted(i["price_per_sqm"] for i in items)
    median = ppms[len(ppms) // 2]
    for i in items:
        avg = sd.DISTRICTS.get(i["district"], median)
        i["district_avg_ppm"] = avg
        ratio = i["price_per_sqm"] / avg if avg else 1
        i["deal_score"] = max(0, min(100, round((1.3 - ratio) / 0.6 * 100)))
        i["is_good_deal"] = i["deal_score"] >= 65
    items.sort(key=lambda x: x["deal_score"], reverse=True)
    return items


def _fetch_apify_sync(actor: str, run_input: dict):
    token = os.environ["APIFY_TOKEN"]
    url = f"{APIFY_BASE}/acts/{actor}/run-sync-get-dataset-items?token={token}"
    resp = requests.post(url, json=run_input, timeout=120)
    resp.raise_for_status()
    data = resp.json()
    return data if isinstance(data, list) else data.get("items", [])


async def fetch_live(max_items: int = 30):
    actor = os.environ.get("APIFY_ACTOR", "azzouzana~immobilienscout24-de-search-results-scraper-by-search-url")
    search_url = os.environ.get(
        "HOUSE_SEARCH_URL",
        "https://www.immobilienscout24.de/Suche/de/berlin/berlin/wohnung-mieten",
    )
    run_input = {
        "startUrls": [{"url": search_url}],
        "maxItems": max_items,
        "maxResults": max_items,
        "proxyConfiguration": {"useApifyProxy": True, "apifyProxyGroups": ["RESIDENTIAL"]},
    }
    raw = await asyncio.to_thread(_fetch_apify_sync, actor, run_input)
    items = [n for n in (_normalize_apify_item(r) for r in raw if isinstance(r, dict)) if n]
    return _score_live(items)


async def get_listings(n: int = 14):
    """Return (listings, source_label). Uses Apify if a token is set, else sample data."""
    if live_source_enabled():
        try:
            items = await fetch_live(max(n, 30))
            if items:
                return items, "apify"
            logger.warning("Apify returned no listings; falling back to sample data")
        except Exception as e:
            logger.error(f"Apify fetch failed: {e}; falling back to sample data")
    return sd.generate_listings(n), "sample"
