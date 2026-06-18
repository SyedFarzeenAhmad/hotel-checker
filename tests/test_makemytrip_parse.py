import os

import pytest

from search.makemytrip import parse_results

FIXTURE = os.path.join(os.path.dirname(__file__), "fixtures", "mmt_makkah.html")


@pytest.mark.skipif(not os.path.exists(FIXTURE),
                    reason="capture tests/fixtures/mmt_makkah.html first (Task 6)")
def test_parse_results_extracts_hotels_from_fixture():
    html = open(FIXTURE, encoding="utf-8").read()
    hotels = parse_results(html)
    assert len(hotels) >= 5
    assert hotels[0].name
    assert hotels[0].source_site == "MakeMyTrip"
    assert any(h.price_per_night is not None for h in hotels)
