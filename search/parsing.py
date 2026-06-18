from __future__ import annotations

import re


def parse_price_to_int(text: str | None) -> int | None:
    """First run of digits (with commas) in the text -> int. None if no digits."""
    if not text:
        return None
    match = re.search(r"\d[\d,]*", text)
    if not match:
        return None
    digits = match.group(0).replace(",", "")
    return int(digits) if digits else None


def parse_distance_to_m(text: str | None) -> int | None:
    """'180 m' -> 180, '1.2 km' -> 1200. None if no distance found."""
    if not text:
        return None
    km = re.search(r"([\d.]+)\s*km", text, re.IGNORECASE)
    if km:
        return round(float(km.group(1)) * 1000)
    m = re.search(r"([\d.]+)\s*m\b", text, re.IGNORECASE)
    if m:
        return round(float(m.group(1)))
    return None


def parse_rating(text: str | None) -> float | None:
    """First decimal number in the text -> float. None if none."""
    if not text:
        return None
    match = re.search(r"\d+\.\d+|\d+", text)
    return float(match.group(0)) if match else None


def parse_reviews_count(text: str | None) -> int | None:
    if not text:
        return None
    match = re.search(r"([\d,]+)\s*review", text, re.IGNORECASE)
    if not match:
        return None
    return int(match.group(1).replace(",", ""))


def has_free_cancellation(text: str | None) -> bool:
    if not text:
        return False
    return "free cancellation" in text.lower()
