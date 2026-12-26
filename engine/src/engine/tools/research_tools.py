"""CAPTCHA-free public research & real-world contact lookup tools (stdlib only).

Provides:
- `places.find_contacts`: OpenStreetMap Nominatim + Overpass API directory lookup
  for real schools, churches, hospitals, clinics, agencies, offices, hotels, and shops
  with optional `without_website` and `require_contact` filters.
- `web.fetch`: Direct HTTP HTML text, link, email, and phone extraction.
- `web.search_wiki`: Wikipedia Search API lookup for verified reference info.
"""

from __future__ import annotations

import asyncio
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from typing import Any

from engine.tools.registry import ToolRegistry, ToolSpec

USER_AGENT = "OpenskillAgent/1.0 (local desktop research)"
BROWSER_LIKE_UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36 OpenskillAgent/1.0"
)
OVERPASS_ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://lz4.overpass-api.de/api/interpreter",
]

_EMAIL_RE = re.compile(r"\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b")
_PHONE_RE = re.compile(r"(?:\+\d{1,3}[\s.-]?)?(?:\(?\d{2,4}\)?[\s.-]?){2,4}\d{2,4}")
_NOISE_EMAIL_SUFFIXES = (".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".css", ".js")

_CATEGORY_MAP: dict[str, str] = {
    "school": '["amenity"~"school|college|kindergarten|university"]',
    "schools": '["amenity"~"school|college|kindergarten|university"]',
    "academy": '["amenity"~"school|college|kindergarten|university"]',
    "education": '["amenity"~"school|college|kindergarten|university"]',
    "college": '["amenity"~"school|college|kindergarten|university"]',
    "university": '["amenity"~"school|college|kindergarten|university"]',
    "kindergarten": '["amenity"~"school|college|kindergarten|university"]',
    "church": '["amenity"="place_of_worship"]',
    "churches": '["amenity"="place_of_worship"]',
    "mosque": '["amenity"="place_of_worship"]',
    "worship": '["amenity"="place_of_worship"]',
    "religious": '["amenity"="place_of_worship"]',
    "hospital": '["amenity"~"hospital|clinic|doctors|pharmacy|dentist"]',
    "hospitals": '["amenity"~"hospital|clinic|doctors|pharmacy|dentist"]',
    "clinic": '["amenity"~"hospital|clinic|doctors|pharmacy|dentist"]',
    "clinics": '["amenity"~"hospital|clinic|doctors|pharmacy|dentist"]',
    "medical": '["amenity"~"hospital|clinic|doctors|pharmacy|dentist"]',
    "healthcare": '["amenity"~"hospital|clinic|doctors|pharmacy|dentist"]',
    "pharmacy": '["amenity"~"hospital|clinic|doctors|pharmacy|dentist"]',
    "agency": '["office"]',
    "agencies": '["office"]',
    "office": '["office"]',
    "offices": '["office"]',
    "company": '["office"]',
    "ngo": '["office"]',
    "government": '["office"]',
    "business": '["office"]',
    "hotel": '["tourism"~"hotel|guest_house|motel"]',
    "hotels": '["tourism"~"hotel|guest_house|motel"]',
    "lodging": '["tourism"~"hotel|guest_house|motel"]',
    "restaurant": '["amenity"~"restaurant|cafe|fast_food"]',
    "restaurants": '["amenity"~"restaurant|cafe|fast_food"]',
    "cafe": '["amenity"~"restaurant|cafe|fast_food"]',
    "food": '["amenity"~"restaurant|cafe|fast_food"]',
    "shop": '["shop"]',
    "shops": '["shop"]',
    "store": '["shop"]',
    "retail": '["shop"]',
}

_DEFAULT_FILTERS = [
    '["amenity"~"school|college|kindergarten|university"]',
    '["amenity"="place_of_worship"]',
    '["amenity"~"hospital|clinic|doctors|pharmacy|dentist"]',
    '["office"]',
]


class _TextAndLinkExtractor(HTMLParser):
    """Lightweight stdlib HTML extractor skipping scripts/styles/noscript."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._skip_depth = 0
        self._in_title = False
        self.title_parts: list[str] = []
        self.text_parts: list[str] = []
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        low = tag.lower()
        if low in ("script", "style", "noscript"):
            self._skip_depth += 1
            return
        if low == "title":
            self._in_title = True
        if low == "a" and len(self.links) < 40:
            href = dict(attrs).get("href")
            if href and href.startswith(("http://", "https://")):
                if href not in self.links:
                    self.links.append(href)

    def handle_endtag(self, tag: str) -> None:
        low = tag.lower()
        if low in ("script", "style", "noscript") and self._skip_depth > 0:
            self._skip_depth -= 1
        elif low == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:
        if self._skip_depth > 0:
            return
        cleaned = " ".join(data.split())
        if not cleaned:
            return
        if self._in_title:
            self.title_parts.append(cleaned)
        self.text_parts.append(cleaned)


def extract_contacts_from_text(text: str) -> dict[str, list[str]]:
    """Extract deduplicated public emails and phone numbers from visible text."""
    emails: list[str] = []
    for match in _EMAIL_RE.findall(text):
        low = match.lower()
        if low.endswith(_NOISE_EMAIL_SUFFIXES):
            continue
        if match not in emails:
            emails.append(match)
        if len(emails) >= 25:
            break

    phones: list[str] = []
    for raw in _PHONE_RE.findall(text):
        candidate = raw.strip(" .,-")
        digits = re.sub(r"\D", "", candidate)
        if len(digits) < 9 or len(digits) > 15:
            continue
        # Skip obvious date/year ranges like 2020-2025-2026 or single repeated digits
        if re.fullmatch(r"(?:19|20)\d{2}[\s.-]+(?:19|20)\d{2}(?:[\s.-]+(?:19|20)\d{2})?", candidate):
            continue
        if len(set(digits)) <= 2:
            continue
        if candidate not in phones:
            phones.append(candidate)
        if len(phones) >= 25:
            break

    return {"emails": emails, "phones": phones}


def fetch_web_page(url: str, timeout_s: float = 15.0) -> dict[str, Any]:
    """Fetch a public HTTP/HTTPS web page directly and extract text, links, and contacts."""
    target = str(url or "").strip()
    if not target:
        return {"ok": False, "url": "", "error": "URL is required."}
    if not target.startswith(("http://", "https://")):
        target = "https://" + target
    parsed = urllib.parse.urlparse(target)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return {"ok": False, "url": target, "error": "Only http:// and https:// URLs are allowed."}

    req = urllib.request.Request(
        target,
        headers={
            "User-Agent": BROWSER_LIKE_UA,
            "Accept": "text/html,application/xhtml+xml,text/plain;q=0.9,*/*;q=0.5",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            final_url = resp.geturl()
            raw_bytes = resp.read(512_000)
            charset = resp.headers.get_content_charset() or "utf-8"
            html = raw_bytes.decode(charset, errors="replace")
    except (urllib.error.URLError, TimeoutError, ValueError, OSError) as exc:
        return {"ok": False, "url": target, "error": str(exc)}

    parser = _TextAndLinkExtractor()
    try:
        parser.feed(html)
    except Exception:  # noqa: BLE001
        pass

    text = " ".join(parser.text_parts)
    contacts = extract_contacts_from_text(text)
    return {
        "ok": True,
        "url": final_url,
        "title": " ".join(parser.title_parts).strip(),
        "text": text[:12000],
        "emails": contacts["emails"],
        "phones": contacts["phones"],
        "links": parser.links,
    }


def _category_filters(categories: list[str] | None) -> list[str]:
    if not categories:
        return list(_DEFAULT_FILTERS)
    out: list[str] = []
    for raw in categories:
        key = str(raw or "").strip().lower()
        filt = _CATEGORY_MAP.get(key)
        if filt and filt not in out:
            out.append(filt)
    return out or list(_DEFAULT_FILTERS)


def _resolve_nominatim_location(location: str, timeout_s: float = 15.0) -> dict[str, Any]:
    encoded = urllib.parse.quote(location.strip())
    url = f"https://nominatim.openstreetmap.org/search?q={encoded}&format=json&limit=1&addressdetails=1"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        data = json.loads(resp.read().decode("utf-8", errors="replace"))
    if not isinstance(data, list) or not data:
        raise ValueError(f"Could not locate '{location}' on OpenStreetMap.")
    hit = data[0]
    area_id: int | None = None
    if hit.get("osm_type") == "relation" and hit.get("osm_id"):
        area_id = 3600000000 + int(hit["osm_id"])
    raw_bbox = hit.get("boundingbox")
    bbox: tuple[str, str, str, str] | None = None
    if isinstance(raw_bbox, list) and len(raw_bbox) == 4:
        # Nominatim returns [south, north, west, east]
        south, north, west, east = (str(x) for x in raw_bbox)
        bbox = (south, north, west, east)
    return {
        "display_name": str(hit.get("display_name") or location),
        "area_id": area_id,
        "bbox": bbox,
    }


def build_overpass_query(
    area_id: int | None,
    bbox: tuple[str, str, str, str] | None,
    tag_filters: list[str],
    without_website: bool,
    require_contact: bool,
    limit: int,
) -> str:
    """Build an Overpass QL query for real POI contact lookup."""
    lines = ["[out:json][timeout:25];"]
    if area_id is not None:
        lines.append(f"area({int(area_id)})->.searchArea;")
        selector = "(area.searchArea)"
    elif bbox is not None:
        south, north, west, east = bbox
        selector = f"({south},{west},{north},{east})"
    else:
        raise ValueError("Either area_id or bbox is required to build an Overpass query.")

    no_web = '[!"website"][!"contact:website"][!"url"]' if without_website else ""
    contact_keys = ['["phone"]', '["contact:phone"]', '["mobile"]', '["email"]'] if require_contact else [""]

    clauses: list[str] = []
    for filt in tag_filters:
        for ckey in contact_keys:
            clauses.append(f'  nwr["name"]{filt}{ckey}{no_web}{selector};')

    lines.append("(")
    lines.extend(clauses)
    lines.append(");")
    fetch_cap = min(max(int(limit) * 2, 30), 200)
    lines.append(f"out center tags {fetch_cap};")
    return "\n".join(lines)


def parse_overpass_elements(elements: list[dict[str, Any]], limit: int) -> list[dict[str, Any]]:
    """Normalize and deduplicate Overpass elements into clean contact records."""
    results: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str]] = set()
    for el in elements:
        tags = el.get("tags") or {}
        name = str(tags.get("name") or "").strip()
        if not name:
            continue
        phone = str(
            tags.get("phone")
            or tags.get("contact:phone")
            or tags.get("mobile")
            or tags.get("contact:mobile")
            or ""
        ).strip()
        email = str(tags.get("email") or tags.get("contact:email") or "").strip()
        website = str(
            tags.get("website") or tags.get("contact:website") or tags.get("url") or ""
        ).strip()
        dedup_key = (name.lower(), phone.lower(), email.lower())
        if dedup_key in seen:
            continue
        seen.add(dedup_key)

        category = str(
            tags.get("amenity")
            or tags.get("office")
            or tags.get("tourism")
            or tags.get("shop")
            or "organization"
        ).strip()

        addr_parts = [
            str(tags.get(k) or "").strip()
            for k in (
                "addr:housenumber",
                "addr:street",
                "addr:suburb",
                "addr:city",
                "addr:district",
                "addr:state",
            )
        ]
        address = ", ".join(p for p in addr_parts if p)

        center = el.get("center") or {}
        lat = el.get("lat") if el.get("lat") is not None else center.get("lat")
        lon = el.get("lon") if el.get("lon") is not None else center.get("lon")
        el_type = str(el.get("type") or "node")
        el_id = el.get("id")
        source_url = f"https://www.openstreetmap.org/{el_type}/{el_id}" if el_id is not None else ""

        results.append(
            {
                "name": name,
                "category": category,
                "phone": phone,
                "email": email,
                "website": website,
                "address": address,
                "lat": lat,
                "lon": lon,
                "source_url": source_url,
            }
        )
        if len(results) >= limit:
            break
    return results


def _query_overpass(ql: str, timeout_s: float = 30.0) -> list[dict[str, Any]]:
    body = urllib.parse.urlencode({"data": ql}).encode("utf-8")
    last_err: Exception | None = None
    for endpoint in OVERPASS_ENDPOINTS:
        req = urllib.request.Request(endpoint, data=body, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace"))
                els = data.get("elements")
                if isinstance(els, list):
                    return els
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
            last_err = exc
            continue
    raise RuntimeError(f"All Overpass mirrors failed: {last_err}")


def find_places_sync(
    location: str,
    categories: list[str] | None = None,
    without_website: bool = False,
    require_contact: bool = True,
    limit: int = 25,
) -> dict[str, Any]:
    capped_limit = max(1, min(int(limit or 25), 100))
    try:
        loc_info = _resolve_nominatim_location(location)
        filters = _category_filters(categories)
        ql = build_overpass_query(
            area_id=loc_info["area_id"],
            bbox=loc_info["bbox"],
            tag_filters=filters,
            without_website=without_website,
            require_contact=require_contact,
            limit=capped_limit,
        )
        elements = _query_overpass(ql)
        results = parse_overpass_elements(elements, capped_limit)
        return {
            "ok": True,
            "source": "OpenStreetMap (Nominatim + Overpass API)",
            "location": loc_info["display_name"],
            "without_website": without_website,
            "require_contact": require_contact,
            "count": len(results),
            "results": results,
        }
    except Exception as exc:  # noqa: BLE001
        return {
            "ok": False,
            "location": location,
            "error": str(exc),
            "results": [],
        }


def search_wikipedia_sync(query: str, limit: int = 5) -> dict[str, Any]:
    capped = max(1, min(int(limit or 5), 15))
    params = urllib.parse.urlencode(
        {
            "action": "query",
            "list": "search",
            "srsearch": str(query or "").strip(),
            "format": "json",
            "srlimit": capped,
        }
    )
    url = f"https://en.wikipedia.org/w/api.php?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=15.0) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
        hits = data.get("query", {}).get("search") or []
        results = []
        for h in hits:
            title = str(h.get("title") or "")
            snippet = re.sub(r"<[^>]+>", "", str(h.get("snippet") or "")).strip()
            results.append(
                {
                    "title": title,
                    "snippet": snippet,
                    "url": "https://en.wikipedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_")),
                }
            )
        return {"ok": True, "query": query, "count": len(results), "results": results}
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
        return {"ok": False, "query": query, "error": str(exc), "results": []}


def register_research_tools(registry: ToolRegistry) -> None:
    async def places_find_contacts(args: dict[str, Any]) -> str:
        res = await asyncio.to_thread(
            find_places_sync,
            str(args["location"]),
            list(args.get("categories") or []),
            bool(args.get("without_website", False)),
            bool(args.get("require_contact", True)),
            int(args.get("limit") or 25),
        )
        return json.dumps(res, indent=2, ensure_ascii=False)

    async def web_fetch(args: dict[str, Any]) -> str:
        res = await asyncio.to_thread(fetch_web_page, str(args["url"]))
        return json.dumps(res, indent=2, ensure_ascii=False)

    async def web_search_wiki(args: dict[str, Any]) -> str:
        res = await asyncio.to_thread(
            search_wikipedia_sync,
            str(args["query"]),
            int(args.get("limit") or 5),
        )
        return json.dumps(res, indent=2, ensure_ascii=False)

    specs = [
        ToolSpec(
            "places.find_contacts",
            (
                "Search real, verified, publicly listed businesses, schools, churches, hospitals, "
                "clinics, agencies, offices, hotels, or shops in any city/region/country via "
                "OpenStreetMap (zero CAPTCHA). Returns real phone numbers, emails, addresses, "
                "and can filter specifically to places WITHOUT a website."
            ),
            {
                "type": "object",
                "properties": {
                    "location": {
                        "type": "string",
                        "description": "City, region, or country (e.g., 'Ghana', 'Accra, Ghana', 'Kumasi')",
                    },
                    "categories": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Optional list such as ['school', 'church', 'hospital', 'clinic', 'agency']",
                    },
                    "without_website": {
                        "type": "boolean",
                        "description": "If true, return only places with NO website listed on OpenStreetMap",
                    },
                    "require_contact": {
                        "type": "boolean",
                        "description": "If true (default), return only places with a phone number or email",
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of results to return (default 25, max 100)",
                    },
                },
                "required": ["location"],
            },
            places_find_contacts,
        ),
        ToolSpec(
            "web.fetch",
            (
                "Fetch a public web page directly over HTTP and extract its title, clean readable "
                "text, publicly listed emails, phone numbers, and links (no CAPTCHA/Playwright required)."
            ),
            {
                "type": "object",
                "properties": {"url": {"type": "string"}},
                "required": ["url"],
            },
            web_fetch,
        ),
        ToolSpec(
            "web.search_wiki",
            (
                "Search Wikipedia for verified public reference articles, lists of institutions, "
                "organizations, or factual background (zero CAPTCHA)."
            ),
            {
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "limit": {"type": "integer", "description": "Default 5, max 15"},
                },
                "required": ["query"],
            },
            web_search_wiki,
        ),
    ]
    for spec in specs:
        registry.register(spec)
