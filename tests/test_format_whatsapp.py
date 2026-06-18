from datetime import date
from search.models import City, SortBy, SearchRequest, HotelResult
from format_whatsapp import filter_and_sort, format_whatsapp, walk_minutes, MAX_RESULTS


def _req(sort_by, budget=15000, city=City.MAKKAH):
    return SearchRequest(
        city=city, check_in=date(2026, 6, 22), check_out=date(2026, 6, 24),
        guests=2, budget_per_night=budget, sort_by=sort_by,
    )


def _hotel(name, price, rating=4.0, reviews=100, dist=500, free=True, site="Booking.com"):
    return HotelResult(
        name=name, price_per_night=price, rating=rating, reviews_count=reviews,
        distance_from_mosque_m=dist, free_cancellation=free, area="Central",
        link="https://example.com/" + name.replace(" ", ""), source_site=site,
    )


def test_filter_keeps_only_within_budget_then_flags_true():
    hotels = [_hotel("A", 9000), _hotel("B", 20000), _hotel("C", 14000)]
    out, within_budget = filter_and_sort(hotels, _req(SortBy.PRICE, budget=15000))
    assert within_budget is True
    assert [h.name for h in out] == ["A", "C"]


def test_when_nothing_in_budget_falls_back_to_cheapest_and_flags_false():
    hotels = [_hotel("A", 30000), _hotel("B", 25000)]
    out, within_budget = filter_and_sort(hotels, _req(SortBy.PRICE, budget=15000))
    assert within_budget is False
    assert [h.name for h in out] == ["B", "A"]   # cheapest first


def test_sort_by_distance_puts_nearest_first_unknowns_last():
    hotels = [_hotel("Far", 9000, dist=900), _hotel("Near", 9000, dist=150),
              _hotel("Unknown", 9000, dist=None)]
    out, _ = filter_and_sort(hotels, _req(SortBy.DISTANCE))
    assert [h.name for h in out] == ["Near", "Far", "Unknown"]


def test_sort_by_rating_puts_highest_first():
    hotels = [_hotel("Low", 9000, rating=3.5), _hotel("High", 9000, rating=4.8)]
    out, _ = filter_and_sort(hotels, _req(SortBy.RATING))
    assert [h.name for h in out] == ["High", "Low"]


def test_results_are_trimmed_to_max():
    hotels = [_hotel(f"H{i}", 1000 + i) for i in range(20)]
    out, _ = filter_and_sort(hotels, _req(SortBy.PRICE, budget=999999))
    assert len(out) == MAX_RESULTS


def test_walk_minutes_rounds_to_at_least_one():
    assert walk_minutes(0) == 1
    assert walk_minutes(80) == 1
    assert walk_minutes(240) == 3


def test_format_whatsapp_makkah_contains_key_fields():
    hotels = [_hotel("Swissotel Al Maqam", 14200, rating=4.5, reviews=3120, dist=180, free=True)]
    text = format_whatsapp(hotels, _req(SortBy.DISTANCE), within_budget=True, as_of="19 Jun")
    assert "\U0001F54B" in text
    assert "Makkah" in text
    assert "Masjid al-Haram" in text
    assert "Swissotel Al Maqam" in text
    assert "14,200" in text
    assert "180m" in text
    assert "3 min walk" in text
    assert "3,120 reviews" in text
    assert "Free cancellation" in text
    assert "19 Jun" in text


def test_format_whatsapp_madinah_uses_nabawi_and_mosque_emoji():
    hotels = [_hotel("Anwar Al Madinah", 9000, dist=300, site="MakeMyTrip")]
    text = format_whatsapp(hotels, _req(SortBy.DISTANCE, city=City.MADINAH))
    assert "\U0001F54C" in text
    assert "Masjid an-Nabawi" in text
    assert "Madinah" in text


def test_format_whatsapp_omits_unknown_fields():
    h = HotelResult(name="Bare", price_per_night=9000, rating=None, reviews_count=None,
                    distance_from_mosque_m=None, free_cancellation=None, area=None,
                    link=None, source_site="Booking.com")
    text = format_whatsapp([h], _req(SortBy.PRICE))
    assert "Bare" in text
    assert "reviews" not in text          # no reviews line fragment
    assert "min walk" not in text         # no distance fragment
    assert "cancellation" not in text     # no free-cancel fragment
