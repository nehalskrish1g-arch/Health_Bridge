"""
Free OpenStreetMap (Nominatim + Overpass) Physical Pharmacy Discovery Service for CareAI.

Rules:
  - Uses free, unauthenticated OpenStreetMap Nominatim + Overpass endpoints (0 paid APIs).
  - Never invents pharmacy names, addresses, phone numbers, ratings, hours, or stock.
  - Calculates distance (km) strictly from finite coordinates via Haversine formula.
  - Respects Nominatim rate limits (>= 1.0s between live calls) and uses bounded in-memory
    TTL caching (never persisted to disk or database).
  - Never logs coordinates or user queries; falls back truthfully to external OSM search URLs.
"""
from __future__ import annotations

import json
import math
import re
import threading
import time
from typing import Any
from urllib.error import URLError
from urllib.parse import quote_plus, urlencode
from urllib.request import Request, urlopen

_OSM_USER_AGENT = "HealthBridge-CareAI/1.0 (educational-health-awareness)"
_NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
_OVERPASS_URL = "https://overpass-api.de/api/interpreter"
_REQUEST_TIMEOUT_SEC = 4.5
_SEARCH_RADIUS_METERS = 3500
_MAX_PHARMACY_RESULTS = 8

_CACHE_TTL_SECONDS = 600.0
_MAX_CACHE_ENTRIES = 128
_NOMINATIM_MIN_INTERVAL_SEC = 1.0
_CACHE_LOCK = threading.Lock()
_GEOCODE_CACHE: dict[str, tuple[float, tuple[float, float] | None]] = {}
_OVERPASS_CACHE: dict[tuple[float, float, bool], tuple[float, list[dict[str, Any]]]] = {}
_LAST_NOMINATIM_CALL = 0.0


def clear_pharmacy_caches() -> None:
    """Clear in-memory Nominatim/Overpass caches (intended for tests)."""
    global _LAST_NOMINATIM_CALL
    with _CACHE_LOCK:
        _GEOCODE_CACHE.clear()
        _OVERPASS_CACHE.clear()
        _LAST_NOMINATIM_CALL = 0.0


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return round(2.0 * r * math.asin(math.sqrt(a)), 2)


def _http_get_json(url: str, timeout: float = _REQUEST_TIMEOUT_SEC) -> Any:
    req = Request(url, headers={"User-Agent": _OSM_USER_AGENT, "Accept": "application/json"})
    with urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _http_post_form_json(url: str, data: dict[str, str], timeout: float = _REQUEST_TIMEOUT_SEC) -> Any:
    body = urlencode(data).encode("utf-8")
    req = Request(
        url,
        data=body,
        headers={
            "User-Agent": _OSM_USER_AGENT,
            "Accept": "application/json",
            "Content-Type": "application/x-www-form-urlencoded",
        },
        method="POST",
    )
    with urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _is_valid_indian_nominatim_result(top: dict[str, Any]) -> bool:
    """Validate that a Nominatim result is located in India; reject foreign results."""
    addr = top.get("address")
    if isinstance(addr, dict):
        cc = addr.get("country_code")
        if isinstance(cc, str) and cc.strip():
            return cc.strip().lower() == "in"
        country = addr.get("country")
        if isinstance(country, str) and country.strip():
            return "india" in country.strip().lower()
    display = top.get("display_name")
    if isinstance(display, str) and display.strip():
        low = display.strip().lower()
        if any(f in low for f in ("united states", "canada", "mexico", "united kingdom", "australia")):
            return False
        if "india" in low:
            return True
    return True


def _wait_nominatim_rate_limit() -> None:
    global _LAST_NOMINATIM_CALL
    with _CACHE_LOCK:
        now = time.monotonic()
        elapsed = now - _LAST_NOMINATIM_CALL
        if _LAST_NOMINATIM_CALL > 0.0 and elapsed < _NOMINATIM_MIN_INTERVAL_SEC:
            time.sleep(_NOMINATIM_MIN_INTERVAL_SEC - elapsed)
        _LAST_NOMINATIM_CALL = time.monotonic()


def _parse_indian_coords(data: Any) -> tuple[float, float] | None:
    if not isinstance(data, list) or not data:
        return None
    for top in data:
        if not isinstance(top, dict) or not _is_valid_indian_nominatim_result(top):
            continue
        try:
            lat = float(top["lat"])
            lon = float(top["lon"])
            if math.isfinite(lat) and math.isfinite(lon):
                return (round(lat, 5), round(lon, 5))
        except (KeyError, TypeError, ValueError):
            continue
    return None


def geocode_area_nominatim(query: str) -> tuple[float, float] | None:
    """Resolve a manually entered Indian PIN code or area/city to (lat, lon) via Nominatim with countrycodes=in."""
    cleaned = query.strip()
    norm_key = " ".join(cleaned.lower().split())
    now = time.monotonic()

    with _CACHE_LOCK:
        cached = _GEOCODE_CACHE.get(norm_key)
        if cached is not None and (now - cached[0]) < _CACHE_TTL_SECONDS:
            return cached[1]

    result: tuple[float, float] | None = None
    is_pin = bool(re.fullmatch(r"[1-9][0-9]{5}", cleaned))
    if is_pin:
        _wait_nominatim_rate_limit()
        qs_pin = urlencode(
            {
                "postalcode": cleaned,
                "country": "India",
                "countrycodes": "in",
                "format": "jsonv2",
                "addressdetails": 1,
                "limit": 1,
            }
        )
        result = _parse_indian_coords(_http_get_json(f"{_NOMINATIM_URL}?{qs_pin}"))
        if result is None:
            _wait_nominatim_rate_limit()
            qs_fallback = urlencode(
                {
                    "q": f"{cleaned}, India",
                    "countrycodes": "in",
                    "format": "jsonv2",
                    "addressdetails": 1,
                    "limit": 1,
                }
            )
            result = _parse_indian_coords(_http_get_json(f"{_NOMINATIM_URL}?{qs_fallback}"))
    else:
        _wait_nominatim_rate_limit()
        qs_area = urlencode(
            {
                "q": cleaned,
                "countrycodes": "in",
                "format": "jsonv2",
                "addressdetails": 1,
                "limit": 1,
            }
        )
        result = _parse_indian_coords(_http_get_json(f"{_NOMINATIM_URL}?{qs_area}"))

    with _CACHE_LOCK:
        if len(_GEOCODE_CACHE) >= _MAX_CACHE_ENTRIES:
            _GEOCODE_CACHE.clear()
        _GEOCODE_CACHE[norm_key] = (time.monotonic(), result)
    return result


def _format_osm_address(tags: dict[str, Any]) -> str | None:
    parts = [
        tags.get("addr:housenumber"),
        tags.get("addr:street"),
        tags.get("addr:suburb") or tags.get("addr:neighbourhood"),
        tags.get("addr:city") or tags.get("addr:town") or tags.get("addr:village"),
        tags.get("addr:postcode"),
    ]
    cleaned = [str(p).strip() for p in parts if isinstance(p, str) and str(p).strip()]
    return ", ".join(cleaned) if cleaned else None


def _build_osm_view_url(
    osm_type: Any,
    osm_id: Any,
    lat: float | None,
    lon: float | None,
) -> str | None:
    if (
        osm_type in ("node", "way", "relation")
        and isinstance(osm_id, int)
        and not isinstance(osm_id, bool)
        and osm_id > 0
    ):
        return f"https://www.openstreetmap.org/{osm_type}/{osm_id}"
    if lat is not None and lon is not None:
        return f"https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=17/{lat}/{lon}"
    return None


def fetch_nearby_osm_pharmacies(
    center_lat: float,
    center_lon: float,
    include_origin_in_directions: bool = True,
) -> list[dict[str, Any]]:
    """Query Overpass API for genuine amenity=pharmacy entries around (center_lat, center_lon)."""
    cache_key = (round(center_lat, 4), round(center_lon, 4), bool(include_origin_in_directions))
    now = time.monotonic()
    with _CACHE_LOCK:
        cached = _OVERPASS_CACHE.get(cache_key)
        if cached is not None and (now - cached[0]) < _CACHE_TTL_SECONDS:
            return list(cached[1])

    overpass_ql = (
        f"[out:json][timeout:4];"
        f"(node[\"amenity\"=\"pharmacy\"](around:{_SEARCH_RADIUS_METERS},{center_lat},{center_lon});"
        f"way[\"amenity\"=\"pharmacy\"](around:{_SEARCH_RADIUS_METERS},{center_lat},{center_lon}););"
        f"out center {_MAX_PHARMACY_RESULTS * 2};"
    )
    payload = _http_post_form_json(_OVERPASS_URL, {"data": overpass_ql})
    elements = payload.get("elements") if isinstance(payload, dict) else None
    if not isinstance(elements, list):
        return []

    results: list[dict[str, Any]] = []
    seen_keys: set[tuple[Any, ...]] = set()
    for el in elements:
        if not isinstance(el, dict):
            continue
        tags = el.get("tags") if isinstance(el.get("tags"), dict) else {}
        raw_name = tags.get("name") or tags.get("brand")
        if not isinstance(raw_name, str) or not raw_name.strip():
            continue
        name = raw_name.strip()

        osm_type = el.get("type") if el.get("type") in ("node", "way", "relation") else None
        raw_id = el.get("id")
        osm_id = raw_id if isinstance(raw_id, int) and not isinstance(raw_id, bool) and raw_id > 0 else None

        lat_val = el.get("lat")
        lon_val = el.get("lon")
        if lat_val is None or lon_val is None:
            center = el.get("center") if isinstance(el.get("center"), dict) else {}
            lat_val = center.get("lat")
            lon_val = center.get("lon")

        lat: float | None = None
        lon: float | None = None
        try:
            if lat_val is not None and lon_val is not None:
                cand_lat = round(float(lat_val), 5)
                cand_lon = round(float(lon_val), 5)
                if math.isfinite(cand_lat) and math.isfinite(cand_lon):
                    lat, lon = cand_lat, cand_lon
        except (TypeError, ValueError):
            lat, lon = None, None

        if lat is None and osm_id is None:
            continue

        dedup_key = (osm_type, osm_id) if osm_id is not None else (lat, lon, name)
        if dedup_key in seen_keys:
            continue
        seen_keys.add(dedup_key)

        phone = tags.get("phone") or tags.get("contact:phone")
        phone_clean = str(phone).strip() if isinstance(phone, str) and str(phone).strip() else None
        address = _format_osm_address(tags)

        dist_km: float | None = None
        dir_url: str | None = None
        if lat is not None and lon is not None:
            dist_km = _haversine_km(center_lat, center_lon, lat, lon)
            if include_origin_in_directions:
                dir_url = (
                    f"https://www.openstreetmap.org/directions"
                    f"?engine=fossgis_osrm_car&route={center_lat}%2C{center_lon}%3B{lat}%2C{lon}"
                )
            else:
                dir_url = f"https://www.openstreetmap.org/directions?to={lat}%2C{lon}#map=16/{lat}/{lon}"

        view_url = _build_osm_view_url(osm_type, osm_id, lat, lon)

        results.append(
            {
                "name": name,
                "address": address,
                "phone": phone_clean,
                "lat": lat,
                "lon": lon,
                "distance_km": dist_km,
                "osm_type": osm_type,
                "osm_id": osm_id,
                "view_url": view_url,
                "directions_url": dir_url,
                "source": "OpenStreetMap",
            }
        )

    results.sort(key=lambda item: (item["distance_km"] is None, item["distance_km"] if item["distance_km"] is not None else 0.0))
    trimmed = results[:_MAX_PHARMACY_RESULTS]
    with _CACHE_LOCK:
        if len(_OVERPASS_CACHE) >= _MAX_CACHE_ENTRIES:
            _OVERPASS_CACHE.clear()
        _OVERPASS_CACHE[cache_key] = (time.monotonic(), trimmed)
    return list(trimmed)


def discover_pharmacies(validated: dict[str, Any]) -> dict[str, Any]:
    """
    Perform live OpenStreetMap pharmacy discovery with truthful fallback to an
    external OpenStreetMap search URL if geocoding or Overpass fails.
    """
    mode = validated["mode"]
    lang = validated["language"]

    if mode == "location":
        center_lat = float(validated["lat"])
        center_lon = float(validated["lon"])
        external_map_url = f"https://www.openstreetmap.org/?mlat={center_lat}&mlon={center_lon}#map=15/{center_lat}/{center_lon}"
        query_label = f"{center_lat}, {center_lon}"
        include_origin = True
    else:
        q = validated["query"]
        external_map_url = f"https://www.openstreetmap.org/search?query={quote_plus(q + ', India')}"
        query_label = q
        include_origin = True
        try:
            coords = geocode_area_nominatim(q)
        except (URLError, TimeoutError, ValueError, OSError):
            coords = None
        if coords is None:
            return {
                "status": "ok",
                "language": lang,
                "provider_status": "external_map_provider_fallback",
                "stock_verified": False,
                "ordering_supported": False,
                "persisted": False,
                "query_label": query_label,
                "external_map_url": external_map_url,
                "center": None,
                "pharmacies": [],
                "osm_attribution": "© OpenStreetMap contributors",
                "notice_key": "careai.pharmacy_boundary_notice",
                "disclaimer_key": "careai.pharmacy_safety_disclaimer",
            }
        center_lat, center_lon = coords
        external_map_url = f"https://www.openstreetmap.org/?mlat={center_lat}&mlon={center_lon}#map=15/{center_lat}/{center_lon}"

    try:
        pharmacies = fetch_nearby_osm_pharmacies(
            center_lat, center_lon, include_origin_in_directions=include_origin
        )
        provider_status = "openstreetmap_overpass_live"
    except (URLError, TimeoutError, ValueError, OSError):
        pharmacies = []
        provider_status = "external_map_provider_fallback"

    return {
        "status": "ok",
        "language": lang,
        "provider_status": provider_status,
        "stock_verified": False,
        "ordering_supported": False,
        "persisted": False,
        "query_label": query_label,
        "external_map_url": external_map_url,
        "center": {"lat": center_lat, "lon": center_lon},
        "pharmacies": pharmacies,
        "osm_attribution": "© OpenStreetMap contributors",
        "notice_key": "careai.pharmacy_boundary_notice",
        "disclaimer_key": "careai.pharmacy_safety_disclaimer",
    }
