from __future__ import annotations

import json
import re
from urllib.parse import urlencode

from bs4 import BeautifulSoup

from .models import SearchRequest, HotelResult, City
from .parsing import parse_price_to_int, parse_distance_to_m, parse_rating, has_free_cancellation

SOURCE = "MakeMyTrip"

# MakeMyTrip internal city codes (from the hotel-listing URL). Adding a city is
# one entry here (discover the code by searching it once and reading the URL).
MMT_CITY_CODES: dict[City, str] = {
    City.MAKKAH: "CTMECCA",
    City.MADINAH: "CTMADINA",
}

# ---- DOM selectors: confirmed against tests/fixtures/mmt_makkah.html ----
CARD_SELECTOR = "div.listingRowOuter"
NAME_SELECTOR = "[id^='hlistpg_hotel_name']"
RATING_SELECTOR = "span.ratingWrapper"


def build_listing_url(request: SearchRequest) -> str:
    """Direct MakeMyTrip hotel-listing URL (skips the fragile search form)."""
    code = MMT_CITY_CODES[request.city]
    params = {
        "checkin": request.check_in.strftime("%m%d%Y"),
        "checkout": request.check_out.strftime("%m%d%Y"),
        "city": code,
        "roomStayQualifier": f"{request.guests}e0e",
        "locusId": code,
        "locusType": "city",
        "country": "SA",
    }
    return "https://www.makemytrip.com/hotels/hotel-listing/?" + urlencode(params)


# Landmarks that sit inside Masjid al-Haram / an-Nabawi; walk-time to them is a
# good proxy for distance to the mosque when no explicit metres are given.
_HARAM_LANDMARKS = re.compile(r"Black Stone|Al ?Kaaba|Masjid|Haram|Nabawi|Safa and Marwa|Saee", re.I)
_WALK_M_PER_MIN = 80


def _distance_from_address(addr: str) -> int | None:
    """Metres to the mosque from a MMT address string.

    Handles explicit '2.4 km drive to Masjid Al-Haram' and the walk-time form
    'N minutes walk to Black Stone' (a landmark inside the mosque).
    """
    explicit = parse_distance_to_m(addr)
    if explicit is not None:
        return explicit
    for m in re.finditer(r"(\d+)\s*min(?:ute)?s?\s*walk\s*to\s*([^,]+)", addr, re.IGNORECASE):
        if _HARAM_LANDMARKS.search(m.group(2)):
            return int(m.group(1)) * _WALK_M_PER_MIN
    return None


def _reviews(card) -> int | None:
    text = card.get_text(" ", strip=True)
    m = re.search(r"([\d,]+)\s*(?:Ratings|reviews)", text, re.IGNORECASE)
    return int(m.group(1).replace(",", "")) if m else None


def _free_cancellation_from_text(text: str) -> bool | None:
    if has_free_cancellation(text):
        return True
    if "non-refundable" in text.lower():
        return False
    return None


def _dom_enrichment(soup) -> dict[str, dict]:
    """Map hotel name -> {rating, reviews_count, free_cancellation} from DOM cards.

    The guest rating and review count are not in the JSON-LD, so we read them
    from the visible cards and match back to JSON hotels by name.
    """
    out: dict[str, dict] = {}
    for card in soup.select(CARD_SELECTOR):
        name_el = card.select_one(NAME_SELECTOR)
        if not name_el:
            continue
        name = name_el.get_text(" ", strip=True)
        rating_el = card.select_one(RATING_SELECTOR)
        out[name] = {
            "rating": parse_rating(rating_el.get_text(" ", strip=True)) if rating_el else None,
            "reviews_count": _reviews(card),
            "free_cancellation": _free_cancellation_from_text(card.get_text(" ", strip=True)),
        }
    return out


def _json_hotels(soup) -> list[dict]:
    """Hotel dicts from the JSON-LD ItemList (reliable + complete)."""
    sc = soup.find("script", attrs={"type": "application/ld+json"})
    if not sc or not sc.string:
        return []
    try:
        data = json.loads(sc.string)
    except Exception:
        return []
    for node in data.get("@graph", []) if isinstance(data, dict) else []:
        if isinstance(node, dict) and node.get("@type") == "ItemList":
            return [el.get("item", {}) for el in node.get("itemListElement", [])
                    if isinstance(el, dict)]
    return []


def parse_results(html: str) -> list[HotelResult]:
    """Parse a MakeMyTrip listing page into HotelResults.

    Primary source is the embedded JSON-LD (name, area, exact Haram distance,
    per-night price, link); guest rating / reviews / free-cancellation are
    enriched from the DOM cards by hotel name.
    """
    soup = BeautifulSoup(html, "html.parser")
    enrich = _dom_enrichment(soup)
    hotels: list[HotelResult] = []
    for it in _json_hotels(soup):
        name = it.get("name")
        if not name:
            continue
        addr = ((it.get("address") or {}).get("name") or "").strip()
        area = addr.split(",")[0].strip() or None
        extra = enrich.get(name, {})
        hotels.append(HotelResult(
            name=name,
            price_per_night=parse_price_to_int(it.get("priceRange")),
            rating=extra.get("rating"),
            reviews_count=extra.get("reviews_count"),
            distance_from_mosque_m=_distance_from_address(addr),
            free_cancellation=extra.get("free_cancellation"),
            area=area,
            link=it.get("url"),
            source_site=SOURCE,
        ))
    return hotels


def search(request: SearchRequest, session) -> list[HotelResult]:
    """Live path: go straight to the listing URL, retrying past anti-bot stubs.

    `session` is a BrowserSession (it provides goto_rendered + page).
    """
    url = build_listing_url(request)
    session.goto_rendered(url, CARD_SELECTOR, retries=4)
    for _ in range(3):
        try:
            session.page.mouse.wheel(0, 3000)
            session.page.wait_for_timeout(1000)
        except Exception:
            break
    return parse_results(session.page.content())
