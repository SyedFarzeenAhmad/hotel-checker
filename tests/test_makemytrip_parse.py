import os
from datetime import date

import pytest

from search.models import City, SortBy, SearchRequest
from search.makemytrip import parse_results, build_listing_url

FIXTURE = os.path.join(os.path.dirname(__file__), "fixtures", "mmt_makkah.html")


def test_build_listing_url_has_city_code_and_dates():
    req = SearchRequest(city=City.MAKKAH, check_in=date(2026, 7, 10),
                        check_out=date(2026, 7, 12), guests=2,
                        budget_per_night=15000, sort_by=SortBy.DISTANCE)
    url = build_listing_url(req)
    assert "city=CTMECCA" in url
    assert "checkin=07102026" in url
    assert "checkout=07122026" in url


@pytest.mark.skipif(not os.path.exists(FIXTURE),
                    reason="capture tests/fixtures/mmt_makkah.html first (Task 6)")
def test_parse_results_extracts_hotels_from_fixture():
    html = open(FIXTURE, encoding="utf-8").read()
    hotels = parse_results(html)
    assert len(hotels) >= 5
    assert hotels[0].name
    assert hotels[0].source_site == "MakeMyTrip"
    assert all(h.link and h.link.startswith("http") for h in hotels if h.link)
    assert any(h.price_per_night is not None for h in hotels)
    assert any(h.rating is not None for h in hotels)
    assert any(h.distance_from_mosque_m is not None for h in hotels)
