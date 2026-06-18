from __future__ import annotations

from bs4 import BeautifulSoup

from .models import SearchRequest, HotelResult, CITY_LANDMARKS
from .parsing import (
    parse_price_to_int, parse_distance_to_m, parse_rating,
    parse_reviews_count, has_free_cancellation,
)

SOURCE = "MakeMyTrip"

# ---- selectors: confirm against tests/fixtures/mmt_makkah.html ----
# MakeMyTrip class names are hashed and change; these are starting points and
# MUST be verified against a captured fixture before relying on them.
CARD_SELECTOR = "div.listingRowOuter"
NAME_SELECTOR = "#hlistpg_hotel_name"
PRICE_SELECTOR = "#hlistpg_hotel_shown_price"
RATING_SELECTOR = ".rating-block, .latoBlack.font22"
REVIEWS_SELECTOR = ".reviewParas, .ratingsCount"
DISTANCE_SELECTOR = ".locationInfo, .distanceTag"
AREA_SELECTOR = ".locationInfo"
LINK_SELECTOR = "a#hlistpg_hotel_name"


def _text(card, selector: str) -> str | None:
    el = card.select_one(selector)
    return el.get_text(" ", strip=True) if el else None


def _link(card) -> str | None:
    el = card.select_one(LINK_SELECTOR)
    href = el.get("href") if el else None
    if not href:
        return None
    return href if href.startswith("http") else "https://www.makemytrip.com" + href


def _free_cancellation(card) -> bool | None:
    text = card.get_text(" ", strip=True)
    if has_free_cancellation(text):
        return True
    if "non-refundable" in text.lower():
        return False
    return None


def parse_results(html: str) -> list[HotelResult]:
    """Pure: parse a rendered MakeMyTrip results page into HotelResults."""
    soup = BeautifulSoup(html, "html.parser")
    hotels: list[HotelResult] = []
    for card in soup.select(CARD_SELECTOR):
        name = _text(card, NAME_SELECTOR)
        if not name:
            continue
        hotels.append(HotelResult(
            name=name,
            price_per_night=parse_price_to_int(_text(card, PRICE_SELECTOR)),
            rating=parse_rating(_text(card, RATING_SELECTOR)),
            reviews_count=parse_reviews_count(_text(card, REVIEWS_SELECTOR)),
            distance_from_mosque_m=parse_distance_to_m(_text(card, DISTANCE_SELECTOR)),
            free_cancellation=_free_cancellation(card),
            area=_text(card, AREA_SELECTOR),
            link=_link(card),
            source_site=SOURCE,
        ))
    return hotels


def search(request: SearchRequest, page) -> list[HotelResult]:
    """Live path: drive the MakeMyTrip hotel search by interaction.

    MakeMyTrip has no clean results URL, so we navigate the UI. These steps are
    best-effort; if a widget can't be driven, the operator completes it by hand
    in the visible browser during the assisted run, then results are read once
    the listing renders.
    """
    term = CITY_LANDMARKS[request.city].search_term
    page.goto("https://www.makemytrip.com/hotels/", wait_until="domcontentloaded", timeout=60000)
    try:
        page.locator("#city").first.click(timeout=15000)
        page.locator("input#city").first.fill(term)
        page.get_by_text(term, exact=False).first.click(timeout=10000)
    except Exception:
        # Leave the operator to complete city/date/guest selection by hand.
        pass
    page.wait_for_selector(CARD_SELECTOR, timeout=60000)
    return parse_results(page.content())
