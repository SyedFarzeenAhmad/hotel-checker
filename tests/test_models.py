from datetime import date
from search.models import (
    City, SortBy, Landmark, CITY_LANDMARKS, SearchRequest, HotelResult,
)


def test_nights_is_checkout_minus_checkin():
    req = SearchRequest(
        city=City.MAKKAH, check_in=date(2026, 6, 22), check_out=date(2026, 6, 24),
        guests=2, budget_per_night=15000, sort_by=SortBy.DISTANCE,
    )
    assert req.nights == 2


def test_default_currency_is_inr():
    req = SearchRequest(
        city=City.MADINAH, check_in=date(2026, 6, 22), check_out=date(2026, 6, 23),
        guests=1, budget_per_night=8000, sort_by=SortBy.PRICE,
    )
    assert req.currency == "INR"


def test_city_landmarks_cover_both_cities():
    assert set(CITY_LANDMARKS) == {City.MAKKAH, City.MADINAH}
    assert CITY_LANDMARKS[City.MAKKAH].name == "Masjid al-Haram"
    assert CITY_LANDMARKS[City.MADINAH].name == "Masjid an-Nabawi"
    assert isinstance(CITY_LANDMARKS[City.MAKKAH], Landmark)


def test_hotel_result_allows_unknown_fields_as_none():
    h = HotelResult(
        name="Test Hotel", price_per_night=9000, rating=4.2, reviews_count=None,
        distance_from_mosque_m=None, free_cancellation=None, area=None,
        link=None, source_site="Booking.com",
    )
    assert h.name == "Test Hotel"
    assert h.reviews_count is None
