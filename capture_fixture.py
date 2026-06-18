"""Save a real, rendered hotel results page to tests/fixtures/.

Usage:
    python capture_fixture.py booking_makkah  "https://www.booking.com/searchresults.html?ss=Makkah&selected_currency=INR"
    python capture_fixture.py mmt_makkah      "https://www.makemytrip.com/hotels/"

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
