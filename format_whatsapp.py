from __future__ import annotations

import math

from search.models import SearchRequest, HotelResult, SortBy, CITY_LANDMARKS

MAX_RESULTS = 8
WALK_METRES_PER_MIN = 80   # ~4.8 km/h; walking time is rounded UP


def walk_minutes(distance_m: int) -> int:
    return max(1, math.ceil(distance_m / WALK_METRES_PER_MIN))


def filter_and_sort(
    results: list[HotelResult], request: SearchRequest
) -> tuple[list[HotelResult], bool]:
    """Return (top results, within_budget_flag).

    Prefer hotels at/under budget. If none qualify, fall back to the cheapest
    available so the agent always has something to send.
    """
    priced = [h for h in results if h.price_per_night is not None]
    within = [h for h in priced if h.price_per_night <= request.budget_per_night]
    within_budget = bool(within)
    pool = within if within_budget else priced

    if request.sort_by == SortBy.PRICE or not within_budget:
        pool = sorted(pool, key=lambda h: h.price_per_night)
    elif request.sort_by == SortBy.RATING:
        pool = sorted(pool, key=lambda h: (h.rating is not None, h.rating or 0.0), reverse=True)
    elif request.sort_by == SortBy.DISTANCE:
        pool = sorted(
            pool,
            key=lambda h: (h.distance_from_mosque_m is None,
                           h.distance_from_mosque_m if h.distance_from_mosque_m is not None else 10**9),
        )
    return pool[:MAX_RESULTS], within_budget


def _sort_label(request: SearchRequest) -> str:
    landmark = CITY_LANDMARKS[request.city]
    return {
        SortBy.PRICE: "price (low to high)",
        SortBy.RATING: "rating",
        SortBy.DISTANCE: f"distance from {landmark.name}",
    }[request.sort_by]


def format_whatsapp(
    results: list[HotelResult], request: SearchRequest,
    within_budget: bool = True, as_of: str = "today",
) -> str:
    landmark = CITY_LANDMARKS[request.city]
    ci = request.check_in.strftime("%d %b")
    co = request.check_out.strftime("%d %b")
    cur = request.currency

    lines: list[str] = []
    lines.append(
        f"{landmark.emoji} Hotels in {request.city.value} | {ci}-{co} | "
        f"{request.guests} guests | Budget {cur} {request.budget_per_night:,}/night"
    )
    lines.append(f"Sorted by: {_sort_label(request)}")
    if not within_budget:
        lines.append(f"(No hotels under {cur} {request.budget_per_night:,} - showing cheapest available)")
    lines.append("")

    for i, h in enumerate(results, start=1):
        head = f"{i}. {h.name}"
        if h.price_per_night is not None:
            head += f" - {cur} {h.price_per_night:,}/night"
        if h.rating is not None:
            head += f" ⭐{h.rating}"
            if h.reviews_count is not None:
                head += f" ({h.reviews_count:,} reviews)"
        lines.append(head)

        bits: list[str] = []
        if h.distance_from_mosque_m is not None:
            bits.append(
                f"{h.distance_from_mosque_m}m from {landmark.name} "
                f"(~{walk_minutes(h.distance_from_mosque_m)} min walk)"
            )
        if h.free_cancellation is True:
            bits.append("✅ Free cancellation")
        elif h.free_cancellation is False:
            bits.append("❌ No free cancellation")
        if bits:
            lines.append("   " + " · ".join(bits))

        loc_bits = [b for b in (h.area, h.source_site) if b]
        if loc_bits:
            lines.append("   " + " · ".join(loc_bits))
        if h.link:
            lines.append(f"   {h.link}")
        lines.append("")

    lines.append(f"(prices as shown on {as_of}, please confirm at booking)")
    return "\n".join(lines)
