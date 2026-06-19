import os
from datetime import date

import pytest

from search.models import City, SortBy, SearchRequest
from search.booking import build_search_url, parse_results

FIXTURE = os.path.join(os.path.dirname(__file__), "fixtures", "booking_makkah.html")


def _req():
    return SearchRequest(city=City.MAKKAH, check_in=date(2026, 7, 10),
                         check_out=date(2026, 7, 12), guests=2,
                         budget_per_night=15000, sort_by=SortBy.DISTANCE)


def test_build_search_url_has_required_params():
    url = build_search_url(_req())
    assert url.startswith("https://www.booking.com/searchresults.html?")
    assert "ss=Makkah" in url
    assert "checkin=2026-07-10" in url
    assert "checkout=2026-07-12" in url
    assert "group_adults=2" in url
    assert "selected_currency=INR" in url


@pytest.mark.skipif(not os.path.exists(FIXTURE),
                    reason="capture tests/fixtures/booking_makkah.html first (Task 6)")
def test_parse_results_extracts_hotels_from_fixture():
    html = open(FIXTURE, encoding="utf-8").read()
    hotels = parse_results(html)
    assert len(hotels) >= 5
    assert hotels[0].name
    assert hotels[0].source_site == "Booking.com"
    assert all(h.link and h.link.startswith("http") for h in hotels)
    assert any(h.distance_from_mosque_m is not None for h in hotels)
    assert any(h.price_per_night is not None for h in hotels)
    assert any(h.rating is not None for h in hotels)
    assert any(h.reviews_count is not None for h in hotels)
    assert any(h.area for h in hotels)
