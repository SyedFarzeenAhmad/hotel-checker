from __future__ import annotations

from urllib.parse import urlencode
from bs4 import BeautifulSoup

from .models import SearchRequest, HotelResult, CITY_LANDMARKS
from .parsing import (
    parse_price_to_int, parse_distance_to_m, parse_rating,
    parse_reviews_count, has_free_cancellation,
)

SOURCE = "Booking.com"

# ---- selectors: confirmed against tests/fixtures/booking_makkah.html ----
# Booking exposes stable data-testid attributes; prefer those over CSS classes.
CARD_SELECTOR = "[data-testid='property-card']"
NAME_SELECTOR = "[data-testid='title']"
PRICE_SELECTOR = "[data-testid='price-and-discounted-price']"
RATING_SELECTOR = "[data-testid='review-score']"
REVIEWS_SELECTOR = "[data-testid='review-score']"
DISTANCE_SELECTOR = "[data-testid='distance']"
AREA_SELECTOR = "[data-testid='address-link']"
LINK_SELECTOR = "a[data-testid='title-link']"


def build_search_url(request: SearchRequest) -> str:
    params = {
        "ss": CITY_LANDMARKS[request.city].search_term,
        "checkin": request.check_in.isoformat(),
        "checkout": request.check_out.isoformat(),
        "group_adults": request.guests,
        "group_children": 0,
        "no_rooms": 1,
        "selected_currency": request.currency,
    }
    return "https://www.booking.com/searchresults.html?" + urlencode(params)


def _text(card, selector: str) -> str | None:
    el = card.select_one(selector)
    return el.get_text(" ", strip=True) if el else None


def _link(card) -> str | None:
    el = card.select_one(LINK_SELECTOR)
    if not el or not el.get("href"):
        return None
    href = el["href"]
    if not href.startswith("http"):
        href = "https://www.booking.com" + href
    # Strip the long tracking query string for a clean, shareable link.
    return href.split("?")[0]


def _free_cancellation(card) -> bool | None:
    text = card.get_text(" ", strip=True)
    if has_free_cancellation(text):
        return True
    if "non-refundable" in text.lower():
        return False
    return None


def parse_results(html: str) -> list[HotelResult]:
    """Pure: parse a rendered Booking.com results page into HotelResults.

    Prices here are the value shown on the card (Booking shows the STAY TOTAL);
    `search()` converts that to per-night using the request's night count.
    """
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


def search(request: SearchRequest, session) -> list[HotelResult]:
    """Live path: navigate to the results page and parse per-night prices.

    `session` is a BrowserSession (provides goto_rendered + page).
    """
    session.goto_rendered(build_search_url(request), CARD_SELECTOR, retries=3)
    results = parse_results(session.page.content())
    nights = request.nights
    if nights > 0:
        for h in results:
            if h.price_per_night is not None:
                h.price_per_night = round(h.price_per_night / nights)
    return results
