from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import Enum


class City(str, Enum):
    MAKKAH = "Makkah"
    MADINAH = "Madinah"


class SortBy(str, Enum):
    PRICE = "price"
    RATING = "rating"
    DISTANCE = "distance"


@dataclass(frozen=True)
class Landmark:
    name: str          # e.g. "Masjid al-Haram"
    search_term: str   # term typed into the site's search box, e.g. "Makkah"
    emoji: str         # header emoji for the WhatsApp message


CITY_LANDMARKS: dict[City, Landmark] = {
    City.MAKKAH: Landmark(name="Masjid al-Haram", search_term="Makkah", emoji="\U0001F54B"),
    City.MADINAH: Landmark(name="Masjid an-Nabawi", search_term="Madinah", emoji="\U0001F54C"),
}


@dataclass
class SearchRequest:
    city: City
    check_in: date
    check_out: date
    guests: int
    budget_per_night: int      # in `currency`
    sort_by: SortBy
    currency: str = "INR"

    @property
    def nights(self) -> int:
        return (self.check_out - self.check_in).days


@dataclass
class HotelResult:
    name: str
    price_per_night: int | None
    rating: float | None
    reviews_count: int | None
    distance_from_mosque_m: int | None
    free_cancellation: bool | None     # None == site did not say
    area: str | None
    link: str | None
    source_site: str                   # "Booking.com" or "MakeMyTrip"
