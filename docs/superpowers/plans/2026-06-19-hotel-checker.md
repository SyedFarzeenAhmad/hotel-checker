# Hotel Checker Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A double-click Windows desktop tool that searches Makkah/Madinah hotels on Booking.com and MakeMyTrip (assisted browser, user solves CAPTCHAs), then produces a WhatsApp-ready text block of the top ~8 matches with price, rating, reviews, distance from the holy mosque, and free-cancellation tag.

**Architecture:** One Python program. A Tkinter window collects the search and shows results; a background worker thread drives a single visible Playwright browser across both sites; pure functions handle parsing, budget-filtering, sorting, and WhatsApp formatting (these are unit-tested offline). Each site is an independent module returning the same `HotelResult` shape, so one breaking never affects the other.

**Tech Stack:** Python 3.11+, Playwright (sync API, headed Chromium with a persistent profile), BeautifulSoup4 (parse the rendered DOM), Tkinter (bundled UI), pytest (tests). No paid APIs.

**Reference spec:** `docs/superpowers/specs/2026-06-19-hotel-checker-design.md`

---

## File Structure

```
hotel_checker/
├── run_hotel_checker.bat          # user double-clicks this to launch
├── setup.bat                      # one-time: creates venv, installs deps + browser
├── requirements.txt
├── app.py                         # Tkinter form + results + worker-thread orchestration
├── capture_fixture.py             # dev helper: save a real results page to tests/fixtures/
├── format_whatsapp.py             # filter + sort + render WhatsApp text (pure)
├── search/
│   ├── __init__.py
│   ├── models.py                  # City, SortBy, Landmark, CITY_LANDMARKS, SearchRequest, HotelResult
│   ├── parsing.py                 # pure text parsers: price/distance/rating/reviews/free-cancel
│   ├── browser.py                 # BrowserSession: launch one headed persistent browser
│   ├── booking.py                 # Booking.com: build_url, fetch_html, parse_results, search
│   └── makemytrip.py              # MakeMyTrip: fetch_html, parse_results, search
└── tests/
    ├── __init__.py
    ├── fixtures/                   # saved real results pages (created during build)
    ├── test_models.py
    ├── test_parsing.py
    ├── test_format_whatsapp.py
    ├── test_booking_parse.py
    └── test_makemytrip_parse.py
```

**Boundaries:**
- `models.py` — shared vocabulary, no logic beyond derived properties. Everyone imports from here.
- `parsing.py` — pure string→value helpers. No Playwright, no BeautifulSoup. 100% unit-tested.
- `format_whatsapp.py` — pure list/text transforms. No I/O. 100% unit-tested.
- `browser.py` — the only file that launches a browser.
- `booking.py` / `makemytrip.py` — each: a pure `parse_results(html)` (tested against a saved fixture) plus live navigation glue.
- `app.py` — the only file with Tkinter and threading. Not unit-tested; manual end-to-end check.

---

## Task 1: Project scaffold, dependencies, and launcher scripts

**Files:**
- Create: `hotel_checker/requirements.txt`
- Create: `hotel_checker/setup.bat`
- Create: `hotel_checker/run_hotel_checker.bat`
- Create: `hotel_checker/search/__init__.py` (empty)
- Create: `hotel_checker/tests/__init__.py` (empty)
- Create: `hotel_checker/.gitignore`

- [ ] **Step 1: Create `requirements.txt`**

```
playwright>=1.40
beautifulsoup4>=4.12
pytest>=8.0
```

- [ ] **Step 2: Create `.gitignore`**

```
.venv/
__pycache__/
*.pyc
browser_profile/
hotel_checker.log
```

- [ ] **Step 3: Create `setup.bat`** (one-time setup the user runs once)

```bat
@echo off
echo ============================================
echo  Hotel Checker - one-time setup
echo ============================================
cd /d "%~dp0"

echo.
echo [1/3] Creating a private Python environment...
python -m venv .venv
if errorlevel 1 (
  echo ERROR: Python was not found. Install Python 3.11+ from python.org
  echo and tick "Add Python to PATH" during install, then run setup again.
  pause
  exit /b 1
)

echo.
echo [2/3] Installing required packages...
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt

echo.
echo [3/3] Installing the browser used for searching...
python -m playwright install chromium

echo.
echo Setup complete! You can now double-click run_hotel_checker.bat
pause
```

- [ ] **Step 4: Create `run_hotel_checker.bat`** (daily launcher)

```bat
@echo off
cd /d "%~dp0"
call .venv\Scripts\activate.bat
python app.py
if errorlevel 1 pause
```

- [ ] **Step 5: Create empty package markers**

Create `hotel_checker/search/__init__.py` and `hotel_checker/tests/__init__.py` as empty files.

- [ ] **Step 6: Commit**

```bash
git add hotel_checker/
git commit -m "chore: project scaffold, deps, and launcher scripts"
```

---

## Task 2: Data models (`search/models.py`)

**Files:**
- Create: `hotel_checker/search/models.py`
- Test: `hotel_checker/tests/test_models.py`

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_models.py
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd hotel_checker && python -m pytest tests/test_models.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'search.models'`

- [ ] **Step 3: Implement `search/models.py`**

```python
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
    City.MAKKAH: Landmark(name="Masjid al-Haram", search_term="Makkah", emoji="🕋"),
    City.MADINAH: Landmark(name="Masjid an-Nabawi", search_term="Madinah", emoji="🕌"),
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
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_models.py -v`
Expected: PASS (4 passed)

- [ ] **Step 5: Commit**

```bash
git add hotel_checker/search/models.py hotel_checker/tests/test_models.py
git commit -m "feat: data models for search request and hotel result"
```

---

## Task 3: Pure text parsers (`search/parsing.py`)

These convert messy on-page text into clean values. Fully testable, no browser.

**Files:**
- Create: `hotel_checker/search/parsing.py`
- Test: `hotel_checker/tests/test_parsing.py`

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_parsing.py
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_parsing.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'search.parsing'`

- [ ] **Step 3: Implement `search/parsing.py`**

```python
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
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_parsing.py -v`
Expected: PASS (7 passed)

> Note on ratings: Booking.com scores out of 10, MakeMyTrip out of 5. We keep each site's native scale in `HotelResult.rating` and label the scale in the WhatsApp output per site (handled in Task 4 / site modules). Do NOT try to convert scales here.

- [ ] **Step 5: Commit**

```bash
git add hotel_checker/search/parsing.py hotel_checker/tests/test_parsing.py
git commit -m "feat: pure text parsers for price, distance, rating, reviews, cancellation"
```

---

## Task 4: Filtering, sorting, and WhatsApp formatting (`format_whatsapp.py`)

**Files:**
- Create: `hotel_checker/format_whatsapp.py`
- Test: `hotel_checker/tests/test_format_whatsapp.py`

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_format_whatsapp.py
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
    assert "🕋" in text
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
    assert "🕌" in text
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_format_whatsapp.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'format_whatsapp'`

- [ ] **Step 3: Implement `format_whatsapp.py`**

```python
from __future__ import annotations

from search.models import SearchRequest, HotelResult, SortBy, CITY_LANDMARKS

MAX_RESULTS = 8
WALK_METRES_PER_MIN = 80   # ~4.8 km/h


def walk_minutes(distance_m: int) -> int:
    return max(1, round(distance_m / WALK_METRES_PER_MIN))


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
        f"{landmark.emoji} Hotels in {request.city.value} | {ci}–{co} | "
        f"{request.guests} guests | Budget {cur} {request.budget_per_night:,}/night"
    )
    lines.append(f"Sorted by: {_sort_label(request)}")
    if not within_budget:
        lines.append(f"(No hotels under {cur} {request.budget_per_night:,} — showing cheapest available)")
    lines.append("")

    for i, h in enumerate(results, start=1):
        head = f"{i}. {h.name}"
        if h.price_per_night is not None:
            head += f" — {cur} {h.price_per_night:,}/night"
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
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_format_whatsapp.py -v`
Expected: PASS (10 passed)

- [ ] **Step 5: Commit**

```bash
git add hotel_checker/format_whatsapp.py hotel_checker/tests/test_format_whatsapp.py
git commit -m "feat: budget filter, sorting, and WhatsApp formatting"
```

---

## Task 5: Browser session (`search/browser.py`)

A thin wrapper that launches ONE visible Chromium with a persistent profile and a CAPTCHA detector. Not unit-tested (needs a real browser); verified by a smoke run.

**Files:**
- Create: `hotel_checker/search/browser.py`

- [ ] **Step 1: Implement `search/browser.py`**

```python
from __future__ import annotations

from pathlib import Path
from playwright.sync_api import sync_playwright, Page

PROFILE_DIR = Path(__file__).resolve().parent.parent / "browser_profile"

# Phrases that indicate a CAPTCHA / bot / login wall is blocking us.
BLOCK_MARKERS = [
    "are you a human", "verify you are human", "captcha", "press and hold",
    "unusual traffic", "robot", "sign in to continue", "log in to continue",
]


class BrowserSession:
    """Launches a single visible browser with a saved profile and shares one page."""

    def __init__(self) -> None:
        self._pw = None
        self._context = None
        self.page: Page | None = None

    def __enter__(self) -> "BrowserSession":
        self._pw = sync_playwright().start()
        PROFILE_DIR.mkdir(exist_ok=True)
        self._context = self._pw.chromium.launch_persistent_context(
            user_data_dir=str(PROFILE_DIR),
            headless=False,
            viewport={"width": 1366, "height": 900},
            locale="en-IN",
        )
        self.page = self._context.pages[0] if self._context.pages else self._context.new_page()
        return self

    def is_blocked(self) -> bool:
        """True if the current page looks like a CAPTCHA / login wall."""
        if self.page is None:
            return False
        try:
            body = (self.page.inner_text("body", timeout=2000) or "").lower()
        except Exception:
            return False
        return any(marker in body for marker in BLOCK_MARKERS)

    def __exit__(self, *exc) -> None:
        try:
            if self._context:
                self._context.close()
        finally:
            if self._pw:
                self._pw.stop()
```

- [ ] **Step 2: Smoke-test it manually**

Create a throwaway check (do NOT commit it) `hotel_checker/_smoke_browser.py`:

```python
from search.browser import BrowserSession

with BrowserSession() as s:
    s.page.goto("https://example.com")
    print("Title:", s.page.title())
    print("Blocked?", s.is_blocked())
```

Run: `python _smoke_browser.py`
Expected: a visible browser window opens to example.com, prints `Title: Example Domain` and `Blocked? False`. Close the window / let it finish. Then delete `_smoke_browser.py`.

- [ ] **Step 3: Commit**

```bash
git add hotel_checker/search/browser.py
git commit -m "feat: single visible persistent-profile browser session with block detection"
```

---

## Task 6: Fixture capture helper (`capture_fixture.py`)

A dev tool to save a real rendered results page so we can write parser tests offline. This is REQUIRED before Tasks 7–8 because real selectors must be read from a real page.

**Files:**
- Create: `hotel_checker/capture_fixture.py`

- [ ] **Step 1: Implement `capture_fixture.py`**

```python
"""Save a real, rendered hotel results page to tests/fixtures/.

Usage:
    python capture_fixture.py booking_makkah  "https://www.booking.com/searchresults.html?ss=Makkah&selected_currency=INR"
    python capture_fixture.py mmt_makkah      "https://www.makemytrip.com/hotels/..."

The browser opens visibly. Solve any CAPTCHA / login, wait until the hotel
list is fully visible, then press ENTER in this terminal to save the HTML.
"""
import sys
from pathlib import Path
from search.browser import BrowserSession

FIXTURES = Path(__file__).resolve().parent / "tests" / "fixtures"


def main() -> None:
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    name, url = sys.argv[1], sys.argv[2]
    FIXTURES.mkdir(parents=True, exist_ok=True)
    with BrowserSession() as s:
        s.page.goto(url, wait_until="domcontentloaded", timeout=60000)
        input("Solve any CAPTCHA, wait for hotels to load, then press ENTER to save... ")
        html = s.page.content()
        out = FIXTURES / f"{name}.html"
        out.write_text(html, encoding="utf-8")
        print(f"Saved {len(html):,} chars to {out}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Capture the four fixtures**

Run each, solve CAPTCHA if shown, wait for hotels, press ENTER:

```bash
python capture_fixture.py booking_makkah "https://www.booking.com/searchresults.html?ss=Makkah&selected_currency=INR&group_adults=2&checkin=2026-07-10&checkout=2026-07-12"
python capture_fixture.py booking_madinah "https://www.booking.com/searchresults.html?ss=Madinah&selected_currency=INR&group_adults=2&checkin=2026-07-10&checkout=2026-07-12"
```
For MakeMyTrip, navigate manually to a Makkah and a Madinah results page in the opened browser (search box → Makkah → dates → guests → search), then press ENTER. Save as `mmt_makkah` and `mmt_madinah` (run the script twice; the URL arg can be the MMT homepage `https://www.makemytrip.com/hotels/` since you navigate by hand).

Expected: four files in `tests/fixtures/` — `booking_makkah.html`, `booking_madinah.html`, `mmt_makkah.html`, `mmt_madinah.html`, each tens to hundreds of KB.

- [ ] **Step 3: Commit the helper and fixtures**

```bash
git add hotel_checker/capture_fixture.py hotel_checker/tests/fixtures/*.html
git commit -m "chore: fixture capture helper and saved Makkah/Madinah results pages"
```

---

## Task 7: Booking.com module (`search/booking.py`)

Splits into a pure URL builder (tested), a pure `parse_results(html)` (tested against the captured fixture), and live glue.

**Files:**
- Create: `hotel_checker/search/booking.py`
- Test: `hotel_checker/tests/test_booking_parse.py`

- [ ] **Step 1: Write the failing URL-builder test**

```python
# tests/test_booking_parse.py
from datetime import date
from search.models import City, SortBy, SearchRequest
from search.booking import build_search_url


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
```

- [ ] **Step 2: Run it to verify it fails**

Run: `python -m pytest tests/test_booking_parse.py::test_build_search_url_has_required_params -v`
Expected: FAIL — cannot import `build_search_url`.

- [ ] **Step 3: Implement `build_search_url` + module skeleton in `search/booking.py`**

```python
from __future__ import annotations

from urllib.parse import urlencode
from bs4 import BeautifulSoup

from .models import SearchRequest, HotelResult, City, CITY_LANDMARKS
from .parsing import (
    parse_price_to_int, parse_distance_to_m, parse_rating,
    parse_reviews_count, has_free_cancellation,
)

SOURCE = "Booking.com"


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


def parse_results(html: str) -> list[HotelResult]:
    soup = BeautifulSoup(html, "html.parser")
    hotels: list[HotelResult] = []
    for card in soup.select(CARD_SELECTOR):
        name = _text(card, NAME_SELECTOR)
        if not name:
            continue
        hotels.append(HotelResult(
            name=name,
            price_per_night=_price_per_night(card, request_nights=None),
            rating=parse_rating(_text(card, RATING_SELECTOR)),
            reviews_count=parse_reviews_count(_text(card, REVIEWS_SELECTOR)),
            distance_from_mosque_m=parse_distance_to_m(_text(card, DISTANCE_SELECTOR)),
            free_cancellation=_free_cancellation(card),
            area=_text(card, AREA_SELECTOR),
            link=_link(card),
            source_site=SOURCE,
        ))
    return hotels


# ---- selectors: CONFIRM each against tests/fixtures/booking_makkah.html ----
# Open the fixture in a browser or editor and read the real attributes. Booking
# uses data-testid attributes that are stable across redesigns; prefer those.
CARD_SELECTOR = "[data-testid='property-card']"
NAME_SELECTOR = "[data-testid='title']"
PRICE_SELECTOR = "[data-testid='price-and-discounted-price']"
RATING_SELECTOR = "[data-testid='review-score'] div"
REVIEWS_SELECTOR = "[data-testid='review-score']"
DISTANCE_SELECTOR = "[data-testid='distance']"
AREA_SELECTOR = "[data-testid='address']"
LINK_SELECTOR = "a[data-testid='title-link']"


def _text(card, selector: str) -> str | None:
    el = card.select_one(selector)
    return el.get_text(" ", strip=True) if el else None


def _link(card) -> str | None:
    el = card.select_one(LINK_SELECTOR)
    if not el or not el.get("href"):
        return None
    href = el["href"]
    return href if href.startswith("http") else "https://www.booking.com" + href


def _price_per_night(card, request_nights) -> int | None:
    # Booking's card price is the TOTAL for the stay; we report per-night in the
    # live path (search() passes nights). For fixture tests with unknown nights,
    # return the raw parsed number.
    raw = parse_price_to_int(_text(card, PRICE_SELECTOR))
    if raw is None:
        return None
    if request_nights and request_nights > 0:
        return round(raw / request_nights)
    return raw


def _free_cancellation(card) -> bool | None:
    text = card.get_text(" ", strip=True)
    if has_free_cancellation(text):
        return True
    if "non-refundable" in text.lower():
        return False
    return None


def search(request: SearchRequest, page) -> list[HotelResult]:
    """Live path: navigate, return parsed results with per-night prices."""
    page.goto(build_search_url(request), wait_until="domcontentloaded", timeout=60000)
    page.wait_for_selector(CARD_SELECTOR, timeout=30000)
    html = page.content()
    results = parse_results(html)
    nights = request.nights
    if nights > 0:
        for h in results:
            if h.price_per_night is not None:
                h.price_per_night = round(h.price_per_night / nights)
    return results
```

> **Selector discovery is mandatory here.** The selector constants above are Booking's commonly-used `data-testid` values, but you MUST open `tests/fixtures/booking_makkah.html` and confirm/repair each one. Search the file for a known hotel name to find its card, then read the real attribute names. Update the constants until the test in Step 4 passes against the real fixture.

- [ ] **Step 4: Write the failing fixture-parse test**

Open `tests/fixtures/booking_makkah.html`, pick the FIRST hotel you can see, and read its real values. Fill them into this test, then make `parse_results` extract them:

```python
def test_parse_results_extracts_hotels_from_fixture():
    html = open("tests/fixtures/booking_makkah.html", encoding="utf-8").read()
    hotels = parse_results(html)
    assert len(hotels) >= 5
    first = hotels[0]
    assert first.name                      # non-empty
    assert first.source_site == "Booking.com"
    # At least one hotel on a Makkah page must report a distance and a price:
    assert any(h.distance_from_mosque_m is not None for h in hotels)
    assert any(h.price_per_night is not None for h in hotels)
    # Spot-check ONE known hotel read from the fixture (replace with real values):
    known = next(h for h in hotels if h.name == "<REAL HOTEL NAME FROM FIXTURE>")
    assert known.price_per_night is not None
```

Replace `<REAL HOTEL NAME FROM FIXTURE>` with an actual hotel name from the file.

- [ ] **Step 5: Run the test; iterate selectors until it passes**

Run: `python -m pytest tests/test_booking_parse.py -v`
Expected after selector fixes: PASS (2 passed). If `len(hotels) == 0`, the `CARD_SELECTOR` is wrong — re-inspect the fixture.

- [ ] **Step 6: Commit**

```bash
git add hotel_checker/search/booking.py hotel_checker/tests/test_booking_parse.py
git commit -m "feat: Booking.com URL builder and results parser"
```

---

## Task 8: MakeMyTrip module (`search/makemytrip.py`)

Same shape as Booking, but MakeMyTrip is JS-heavy and navigated by interaction rather than a clean URL. `parse_results(html)` is still pure and tested against the fixture.

**Files:**
- Create: `hotel_checker/search/makemytrip.py`
- Test: `hotel_checker/tests/test_makemytrip_parse.py`

- [ ] **Step 1: Implement `search/makemytrip.py`**

```python
from __future__ import annotations

from bs4 import BeautifulSoup

from .models import SearchRequest, HotelResult, CITY_LANDMARKS
from .parsing import (
    parse_price_to_int, parse_distance_to_m, parse_rating,
    parse_reviews_count, has_free_cancellation,
)

SOURCE = "MakeMyTrip"

# ---- selectors: CONFIRM against tests/fixtures/mmt_makkah.html ----
# MakeMyTrip class names are hashed and change; prefer stable text/aria hooks.
# Read the fixture and update these before relying on them.
CARD_SELECTOR = "div.listingRowOuter"
NAME_SELECTOR = "#hlistpg_hotel_name"
PRICE_SELECTOR = "#hlistpg_hotel_shown_price"
RATING_SELECTOR = ".rating-block, .latoBlack.font22"
REVIEWS_SELECTOR = ".reviewParas, .ratingsCount"
DISTANCE_SELECTOR = ".locationInfo, .distanceTag"
AREA_SELECTOR = ".locationInfo"
LINK_SELECTOR = "a#hlistpg_hotel_name"


def parse_results(html: str) -> list[HotelResult]:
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


def _text(card, selector: str) -> str | None:
    el = card.select_one(selector)
    return el.get_text(" ", strip=True) if el else None


def _link(card) -> str | None:
    el = card.select_one(LINK_SELECTOR)
    href = el.get("href") if el else None
    if not href:
        return None
    return href if href.startswith("http") else "https://www.makemytrip.com" + href


def _free_cancellation(card) -> bool | None:
    text = card.get_text(" ", strip=True)
    if has_free_cancellation(text):
        return True
    if "non-refundable" in text.lower():
        return False
    return None


def search(request: SearchRequest, page) -> list[HotelResult]:
    """Live path: drive the MakeMyTrip hotel search by interaction.

    MakeMyTrip has no clean results URL, so we navigate the UI. Selectors below
    must be confirmed against the live site during the manual end-to-end check.
    """
    term = CITY_LANDMARKS[request.city].search_term
    page.goto("https://www.makemytrip.com/hotels/", wait_until="domcontentloaded", timeout=60000)
    # NOTE: MakeMyTrip frequently shows a modal on load; close it if present.
    try:
        page.get_by_text("Search Hotels", exact=False).first.wait_for(timeout=15000)
    except Exception:
        pass
    # City
    page.locator("#city").click()
    page.locator("input#city").fill(term)
    page.get_by_text(term, exact=False).first.click()
    # Dates and guests are calendar/stepper widgets that change often — the
    # operator completes these by hand during the assisted run if automation
    # misses them. After the results list renders:
    page.wait_for_selector(CARD_SELECTOR, timeout=45000)
    return parse_results(page.content())
```

> **MakeMyTrip live navigation is the most fragile part of the whole app** because MMT has no clean results URL and uses calendar/stepper widgets with hashed class names. The design's "assisted" model covers this: if automation can't complete the date/guest pickers, the operator finishes them by hand in the visible browser, then the code reads results once the list appears. Keep `parse_results` (the tested part) decoupled from this. Confirm `CARD_SELECTOR`/`NAME_SELECTOR` against the fixture.

- [ ] **Step 2: Write the fixture-parse test**

Open `tests/fixtures/mmt_makkah.html`, read a real hotel, fill in values:

```python
# tests/test_makemytrip_parse.py
from search.makemytrip import parse_results


def test_parse_results_extracts_hotels_from_fixture():
    html = open("tests/fixtures/mmt_makkah.html", encoding="utf-8").read()
    hotels = parse_results(html)
    assert len(hotels) >= 5
    assert hotels[0].name
    assert hotels[0].source_site == "MakeMyTrip"
    assert any(h.price_per_night is not None for h in hotels)
```

- [ ] **Step 3: Run; iterate selectors until it passes**

Run: `python -m pytest tests/test_makemytrip_parse.py -v`
Expected after selector fixes: PASS (1 passed). If 0 hotels, fix `CARD_SELECTOR` by inspecting the fixture.

- [ ] **Step 4: Commit**

```bash
git add hotel_checker/search/makemytrip.py hotel_checker/tests/test_makemytrip_parse.py
git commit -m "feat: MakeMyTrip results parser and assisted live navigation"
```

---

## Task 9: Tkinter app with worker thread and assisted-pause (`app.py`)

The UI and orchestration. Runs the search in a worker thread so the window stays responsive; talks to the UI through a thread-safe queue; pauses for CAPTCHA via a `threading.Event`.

**Files:**
- Create: `hotel_checker/app.py`

- [ ] **Step 1: Implement `app.py`**

```python
from __future__ import annotations

import logging
import queue
import threading
import tkinter as tk
from datetime import date, datetime
from tkinter import ttk, messagebox

from search.models import City, SortBy, SearchRequest
from search import booking, makemytrip
from search.browser import BrowserSession
from format_whatsapp import filter_and_sort, format_whatsapp

logging.basicConfig(
    filename="hotel_checker.log", level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
log = logging.getLogger("hotel_checker")

SITES = [("Booking.com", booking.search), ("MakeMyTrip", makemytrip.search)]


class App:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.q: queue.Queue = queue.Queue()
        self.continue_event = threading.Event()
        self.last_text = ""
        root.title("Hotel Checker — Makkah & Madinah")
        self._build_form()
        self._build_results()
        self.root.after(150, self._drain_queue)

    # ---------- UI construction ----------
    def _build_form(self) -> None:
        f = ttk.Frame(self.root, padding=12)
        f.grid(row=0, column=0, sticky="ew")

        ttk.Label(f, text="City").grid(row=0, column=0, sticky="w")
        self.city = ttk.Combobox(f, values=[c.value for c in City], state="readonly")
        self.city.current(0)
        self.city.grid(row=0, column=1, sticky="ew")

        ttk.Label(f, text="Check-in (YYYY-MM-DD)").grid(row=1, column=0, sticky="w")
        self.check_in = ttk.Entry(f)
        self.check_in.grid(row=1, column=1, sticky="ew")

        ttk.Label(f, text="Check-out (YYYY-MM-DD)").grid(row=2, column=0, sticky="w")
        self.check_out = ttk.Entry(f)
        self.check_out.grid(row=2, column=1, sticky="ew")

        ttk.Label(f, text="Guests").grid(row=3, column=0, sticky="w")
        self.guests = ttk.Spinbox(f, from_=1, to=20)
        self.guests.set(2)
        self.guests.grid(row=3, column=1, sticky="ew")

        ttk.Label(f, text="Budget per night (INR)").grid(row=4, column=0, sticky="w")
        self.budget = ttk.Entry(f)
        self.budget.grid(row=4, column=1, sticky="ew")

        ttk.Label(f, text="Sort by").grid(row=5, column=0, sticky="w")
        self.sort = ttk.Combobox(
            f, state="readonly",
            values=["Distance from mosque", "Price", "Rating"],
        )
        self.sort.current(0)
        self.sort.grid(row=5, column=1, sticky="ew")

        self.search_btn = ttk.Button(f, text="Search", command=self._on_search)
        self.search_btn.grid(row=6, column=0, columnspan=2, pady=(8, 0), sticky="ew")
        f.columnconfigure(1, weight=1)

    def _build_results(self) -> None:
        r = ttk.Frame(self.root, padding=12)
        r.grid(row=1, column=0, sticky="nsew")
        self.status = ttk.Label(r, text="Fill the form and click Search.")
        self.status.grid(row=0, column=0, sticky="w")

        self.continue_btn = ttk.Button(r, text="I solved it — Continue",
                                        command=self.continue_event.set)
        # hidden until needed
        self.output = tk.Text(r, width=70, height=20, wrap="word")
        self.output.grid(row=2, column=0, sticky="nsew", pady=(8, 4))
        self.copy_btn = ttk.Button(r, text="Copy for WhatsApp", command=self._copy,
                                   state="disabled")
        self.copy_btn.grid(row=3, column=0, sticky="ew")
        self.root.rowconfigure(1, weight=1)
        self.root.columnconfigure(0, weight=1)
        r.rowconfigure(2, weight=1)
        r.columnconfigure(0, weight=1)

    # ---------- form handling ----------
    def _read_request(self) -> SearchRequest:
        city = City(self.city.get())
        ci = datetime.strptime(self.check_in.get().strip(), "%Y-%m-%d").date()
        co = datetime.strptime(self.check_out.get().strip(), "%Y-%m-%d").date()
        if co <= ci:
            raise ValueError("Check-out must be after check-in.")
        guests = int(self.guests.get())
        budget = int(self.budget.get().replace(",", "").strip())
        sort_map = {"Distance from mosque": SortBy.DISTANCE, "Price": SortBy.PRICE,
                    "Rating": SortBy.RATING}
        return SearchRequest(city=city, check_in=ci, check_out=co, guests=guests,
                             budget_per_night=budget, sort_by=sort_map[self.sort.get()])

    def _on_search(self) -> None:
        try:
            request = self._read_request()
        except Exception as e:
            messagebox.showerror("Check your inputs", str(e))
            return
        self.search_btn.config(state="disabled")
        self.copy_btn.config(state="disabled")
        self.output.delete("1.0", "end")
        threading.Thread(target=self._worker, args=(request,), daemon=True).start()

    # ---------- worker thread ----------
    def _worker(self, request: SearchRequest) -> None:
        all_results = []
        errors = []
        try:
            with BrowserSession() as session:
                for site_name, site_search in SITES:
                    self.q.put(("status", f"Searching {site_name}…"))
                    try:
                        if session.is_blocked():
                            self._wait_for_user(site_name)
                        all_results += site_search(request, session.page)
                    except Exception as e:
                        log.exception("Search failed on %s", site_name)
                        errors.append(site_name)
                        self.q.put(("status", f"⚠️ {site_name} failed — continuing."))
        except Exception as e:
            log.exception("Browser session failed")
            self.q.put(("fatal", str(e)))
            return
        results, within = filter_and_sort(all_results, request)
        as_of = date.today().strftime("%d %b")
        text = format_whatsapp(results, request, within_budget=within, as_of=as_of)
        self.q.put(("done", (text, errors, len(results))))

    def _wait_for_user(self, site_name: str) -> None:
        self.continue_event.clear()
        self.q.put(("need_user", site_name))
        self.continue_event.wait()           # blocks the worker until UI sets it
        self.q.put(("status", f"Resuming {site_name}…"))

    # ---------- UI updates from queue (main thread) ----------
    def _drain_queue(self) -> None:
        try:
            while True:
                kind, payload = self.q.get_nowait()
                if kind == "status":
                    self.status.config(text=payload)
                elif kind == "need_user":
                    self.status.config(
                        text=f"{payload}: please solve the check in the browser, "
                             f"then click Continue.")
                    self.continue_btn.grid(row=1, column=0, sticky="ew", pady=4)
                elif kind == "done":
                    text, errors, n = payload
                    self.continue_btn.grid_remove()
                    self.last_text = text
                    self.output.delete("1.0", "end")
                    self.output.insert("1.0", text)
                    note = f"Done — {n} hotels."
                    if errors:
                        note += f" (couldn't read: {', '.join(errors)})"
                    self.status.config(text=note)
                    self.copy_btn.config(state="normal")
                    self.search_btn.config(state="normal")
                elif kind == "fatal":
                    self.continue_btn.grid_remove()
                    messagebox.showerror("Something went wrong", payload)
                    self.status.config(text="Failed — see hotel_checker.log")
                    self.search_btn.config(state="normal")
        except queue.Empty:
            pass
        self.root.after(150, self._drain_queue)

    def _copy(self) -> None:
        self.root.clipboard_clear()
        self.root.clipboard_append(self.last_text)
        self.status.config(text="Copied! Paste into WhatsApp.")


def main() -> None:
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Launch the app and verify the UI loads**

Run: `python app.py`
Expected: a window opens with the form (City dropdown defaulting to Makkah, date fields, guests spinbox, budget, sort dropdown, Search button) and an empty results area with a disabled "Copy for WhatsApp" button. Close the window.

- [ ] **Step 3: Commit**

```bash
git add hotel_checker/app.py
git commit -m "feat: Tkinter UI with worker thread, assisted-pause, and copy-to-clipboard"
```

---

## Task 10: End-to-end manual verification

**Files:** none (verification only).

- [ ] **Step 1: Run the full test suite**

Run: `python -m pytest -v`
Expected: all tests pass (models, parsing, format, booking parse, mmt parse).

- [ ] **Step 2: Real run — Makkah, sort by distance**

Run: `python app.py`. Fill: City=Makkah, check-in/out a few weeks out, guests=2, budget=15000, sort=Distance. Click Search.
Expected: a visible browser searches Booking.com then MakeMyTrip; if a CAPTCHA appears the status asks you to solve it and shows Continue; after both sites, the results box shows a 🕋 Makkah block with distances from Masjid al-Haram, and "Copy for WhatsApp" becomes enabled.

- [ ] **Step 3: Verify the copy and the fallbacks**

- Click "Copy for WhatsApp", paste into a text editor — confirm the block is well-formed.
- Run again with an impossibly low budget (e.g. 100) — confirm the "showing cheapest available" note appears.
- Run with City=Madinah — confirm 🕌 and "Masjid an-Nabawi" appear.

- [ ] **Step 4: Confirm graceful single-site failure**

Temporarily break one site's `CARD_SELECTOR` (set it to `"nope-no-match"`), run, and confirm the app still returns the other site's results with a "couldn't read: …" note. Then revert the selector.

- [ ] **Step 5: Final commit**

```bash
git add -A
git commit -m "test: end-to-end manual verification pass"
```

---

## Self-Review notes (already reconciled in this plan)

- **Spec coverage:** Makkah+Madinah cities (Task 2 `CITY_LANDMARKS`, Task 9 dropdown); assisted CAPTCHA pause (Task 5 detection, Task 9 `_wait_for_user`); both sites as independent modules (Tasks 7–8); WhatsApp fields incl. distance/reviews/free-cancel (Task 4); sort by price/rating/distance (Task 4); currency forced to INR (Task 2 default + Task 7 `selected_currency`); budget filter with cheapest-fallback (Task 4); per-site failure isolation + log (Task 9 worker try/except + logging); snapshot tests (Tasks 7–8); guided setup (Task 1 `setup.bat`).
- **Type consistency:** `HotelResult`/`SearchRequest` field names are used identically across `format_whatsapp.py`, `booking.py`, `makemytrip.py`, and `app.py`. `filter_and_sort` returns `(list, bool)` and `app.py` unpacks it as such. `search(request, page)` signature is identical in both site modules and called the same way in `app.py`.
- **Known fragility (by design, not a gap):** exact CSS selectors in Tasks 7–8 must be confirmed against captured fixtures (Task 6) and live MMT navigation is assisted. This is inherent to scraping and is handled by the fixture-discovery steps and the assisted-pause model.
```
