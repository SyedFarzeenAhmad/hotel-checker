from search.parsing import (
    parse_price_to_int, parse_distance_to_m, parse_rating,
    parse_reviews_count, has_free_cancellation,
)


def test_parse_price_handles_currency_symbols_and_commas():
    assert parse_price_to_int("₹ 14,200") == 14200
    assert parse_price_to_int("INR 9,800") == 9800
    assert parse_price_to_int("1,23,456") == 123456   # Indian grouping
    assert parse_price_to_int("Price: 7000 per night") == 7000


def test_parse_price_returns_none_when_no_number():
    assert parse_price_to_int("Sold out") is None
    assert parse_price_to_int("") is None
    assert parse_price_to_int(None) is None


def test_parse_distance_metres_and_km():
    assert parse_distance_to_m("180 m from Masjid al-Haram") == 180
    assert parse_distance_to_m("950 m from centre") == 950
    assert parse_distance_to_m("1.2 km from Masjid al-Haram") == 1200
    assert parse_distance_to_m("2 km away") == 2000


def test_parse_distance_returns_none_when_absent():
    assert parse_distance_to_m("City centre") is None
    assert parse_distance_to_m(None) is None


def test_parse_rating():
    assert parse_rating("4.5") == 4.5
    assert parse_rating("Scored 4.2") == 4.2
    assert parse_rating("8.9") == 8.9     # Booking uses /10; kept as-is here
    assert parse_rating("no score") is None


def test_parse_reviews_count():
    assert parse_reviews_count("3,120 reviews") == 3120
    assert parse_reviews_count("1,250 reviews") == 1250
    assert parse_reviews_count("12 reviews") == 12
    assert parse_reviews_count("new") is None


def test_has_free_cancellation():
    assert has_free_cancellation("Free cancellation before 20 Jun") is True
    assert has_free_cancellation("FREE CANCELLATION") is True
    assert has_free_cancellation("Non-refundable") is False
    assert has_free_cancellation("") is False
