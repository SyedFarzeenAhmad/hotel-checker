# Hotel Checker — Design Document

**Date:** 2026-06-19
**Status:** Approved (pending written-spec review)

## 1. Purpose

A simple, double-click desktop tool for a travel agent to look up available hotels
and prices for a customer's trip across **Booking.com** and **MakeMyTrip**, and produce
a **WhatsApp-ready text block** of the best matches to send back to the customer.

**Primary use:** Umrah/Hajj hotel lookups in **Makkah** and **Madinah**, where the single
most important factor for customers is **distance from the holy mosque** (Masjid al-Haram
in Makkah, Masjid an-Nabawi in Madinah). The tool surfaces and can sort by this distance.

The agent currently does this manually by visiting the sites one by one. This tool
automates the search and result-gathering while keeping the agent in the loop for the
parts that bots cannot reliably do (CAPTCHAs, login walls).

## 2. Users & Context

- **Single user:** a non-technical travel agent on Windows 11.
- Wants minimal installation, a double-click launch, and no code editing.
- Uses the tool one customer at a time, on demand.

## 3. Core Requirements

| Area | Decision |
|------|----------|
| Core job | Find available hotels + prices for given criteria |
| Automation style | **Assisted** — a real, visible browser; user steps in for CAPTCHA/login |
| Cities (v1) | **Makkah** and **Madinah** (chosen from a dropdown); each maps to its holy mosque |
| Sites (v1) | Booking.com **and** MakeMyTrip, built as separate, swappable modules |
| Input | Simple form, one customer at a time |
| Input fields | City (Makkah / Madinah), check-in date, check-out date, # guests, budget per night, sort-by (Price / Rating / Distance from holy mosque) |
| Distance landmark | Makkah → Masjid al-Haram; Madinah → Masjid an-Nabawi (configurable per city) |
| Output | WhatsApp-ready text block with a **Copy** button |
| Output fields per hotel | Name, price/night, rating, **distance from holy mosque**, **number of reviews**, **free-cancellation tag**, area, source site, link |
| Results | Top ~8 within budget; sort order chosen per-search (price, rating, or distance from mosque) |
| Tech comfort | Non-technical — double-click launch, guided one-time setup |

### Explicit non-goals (v1)
- **No booking / payment** — the tool only checks and reports.
- **No price monitoring / alerts over time.**
- **No login management** — searching prices does not require an account on either site;
  if a login wall appears, it is handled by the assisted pause (user logs in manually).
- **No batch / spreadsheet input** — one search at a time.
- **No additional sites** beyond Booking.com and MakeMyTrip in v1 (architecture allows
  adding more later).
- **No cities beyond Makkah and Madinah** in v1. Adding another city (e.g. Jeddah) later is
  a config entry mapping the city to its key landmark — no other code changes.

## 4. Approach

**Chosen: Python + Playwright + a built-in Tkinter form window.**

- Tkinter (bundled with Python) provides the form + results window — no extra UI install.
- Playwright drives a single, real, visible browser window that the user can watch and
  assist.
- **Browser strategy (revised during implementation):** the launcher starts the user's
  real Google Chrome with a remote-debugging port and a dedicated profile, and Playwright
  *attaches* to it over CDP. A user-launched Chrome carries no automation fingerprints, so
  anti-bot sites (notably MakeMyTrip, which otherwise serves a blank stub to automated
  browsers) treat it as a genuine visitor. If no such Chrome is found, the code falls back
  to self-launching Chrome with de-automation flags (`--disable-blink-features=
  AutomationControlled`, dropping `--enable-automation`) plus a retry-until-rendered loop.
- Launch via a double-clickable `.bat` file (which also starts Chrome with the debug port).

Rejected alternatives:
- **Drive everyday Chrome via Claude Code each search** — not a standalone double-click
  tool; requires running Claude Code every time. Poor fit for a non-technical daily user.
- **Local Flask web-page form** — prettier, but produces two browser windows (the app UI
  and the automated one), which is confusing, and adds moving parts/installs.

## 5. Architecture & Components

```
hotel_checker/
├── run_hotel_checker.bat      ← user double-clicks this
├── app.py                     ← form window + results display (Tkinter)
├── search/
│   ├── models.py              ← SearchRequest and HotelResult definitions
│   ├── booking.py             ← searches Booking.com
│   ├── makemytrip.py          ← searches MakeMyTrip
│   └── browser.py             ← opens/manages the single visible browser (Playwright)
├── format_whatsapp.py         ← merges/filters/sorts results into WhatsApp text
└── requirements.txt           ← dependency list (used during setup)
```

**Responsibilities:**

- **app.py** — the only part the user interacts with. Shows the form, validates inputs,
  shows progress ("Searching Booking.com…"), handles the assisted "pause for CAPTCHA →
  Continue" interaction, displays results, and provides the Copy button.
- **search/models.py** — the shared vocabulary used by every other piece:
  - `SearchRequest`: city (Makkah / Madinah), check_in, check_out, guests,
    budget_per_night, sort_by (price / rating / distance_from_mosque).
  - `HotelResult`: name, price_per_night, rating, reviews_count, distance_from_mosque_m
    (metres from the city's holy mosque), free_cancellation (true/false/unknown), area,
    link, source_site.
  - `CITY_LANDMARKS`: maps each city to its holy mosque (Makkah → Masjid al-Haram,
    Madinah → Masjid an-Nabawi) and the search term used to anchor the distance. Adding a
    city later is one entry here.
- **search/booking.py** / **search/makemytrip.py** — each takes a `SearchRequest`, drives
  the shared browser, and returns a `list[HotelResult]`. Interchangeable: adding a new site
  later is a new file here and nothing else changes.
- **search/browser.py** — launches one visible browser and shares it across site modules,
  so the whole search happens in a single window.
- **format_whatsapp.py** — merges results from both sites, filters to budget, sorts by the
  chosen key, trims to top ~8, and renders the WhatsApp text.

**Key design principle:** because every site module returns the same `HotelResult` shape,
the UI, sorting, and formatting code never depend on site-specific details. A site module
can be rewritten without touching anything else.

## 6. Data Flow (one search)

1. User fills the form (city, dates, guests, budget, sort-by) and clicks **Search**.
2. App validates inputs (valid dates, check-out after check-in, numeric budget) and echoes
   them back for a quick typo check.
3. A single real browser window opens.
4. **Booking.com** is searched: enter the city, set dates and guests, run search, wait for
   results, read hotels (name, price, rating, reviews count, distance from the holy mosque,
   free-cancellation tag, area, link).
5. **Assisted pause:** if a CAPTCHA or login wall is detected, the window shows
   "Please solve the check in the browser, then click Continue." User solves it and clicks
   Continue; the search resumes.
6. **MakeMyTrip** is searched the same way in the same window.
7. Results are merged, filtered to budget, sorted by the chosen key (price / rating /
   distance from mosque), trimmed to ~8, and shown in the window as a table.
8. User clicks **Copy for WhatsApp**; the formatted text is placed on the clipboard.

**WhatsApp output format (draft) — Makkah example:**
```
🕋 Hotels in Makkah | 22–24 Jun | 2 guests | Budget ₹15000/night
Sorted by: distance from Masjid al-Haram

1. Swissôtel Al Maqam Makkah — ₹14,200/night ⭐4.5 (3,120 reviews)
   180m from Masjid al-Haram (~3 min walk) · ✅ Free cancellation
   Abraj Al Bait · Booking.com
   https://booking.com/...

2. Anjum Hotel Makkah — ₹9,800/night ⭐4.2 (5,400 reviews)
   600m from Masjid al-Haram (~8 min walk) · ❌ No free cancellation
   Jabal Omar · MakeMyTrip
   https://makemytrip.com/...
...
(prices as shown on 19 Jun, please confirm at booking)
```
For Madinah, the header shows 🕌 and distances read "from Masjid an-Nabawi". A field that a
site doesn't report (e.g. free-cancellation unknown, or distance missing) is simply omitted
for that hotel rather than shown as blank.

## 7. Error Handling

- **Site times out / won't load** → show "⚠️ Booking.com didn't respond — showing
  MakeMyTrip results only." One site failing never blocks the other.
- **No hotels within budget** → "No hotels found under ₹X. Showing the 8 cheapest
  available instead." Always return something useful.
- **Site layout changed (cannot read results)** → "Couldn't read results from
  MakeMyTrip — its website may have changed. Booking.com results are below." Names the
  specific module that needs updating.
- **User closes browser mid-search** → "Search cancelled," handled gracefully.
- A plain-language **log file** is written each run to aid fixing the correct site module.

## 8. Testing Strategy

- **Saved-page (snapshot) tests:** store a few real Booking.com / MakeMyTrip **Makkah and
  Madinah** results pages as local files; test that the extraction code correctly pulls
  names, prices, ratings, review counts, distance from the holy mosque, and the
  free-cancellation tag. Fast, offline, repeatable, and do not touch the live sites.
- **Formatter tests:** given a fixed set of `HotelResult`s, assert the budget filter, sort,
  top-8 trim, and WhatsApp text render exactly as expected.
- **One manual end-to-end check** during setup: a real run against both live sites to
  confirm the full flow works on the user's machine.

## 9. Setup (one-time, guided)

1. Install Python (single download; tick "Add Python to PATH").
2. Run one setup command that installs dependencies + the Playwright browser automatically.
3. Double-click `run_hotel_checker.bat` to open the form window.

Daily use thereafter: double-click → fill form → search → copy.

## 10. Risks & Notes

- **Anti-bot measures** are the main ongoing risk. **Findings from implementation:**
  Booking.com automates cleanly. MakeMyTrip actively blocks automated browsers, serving a
  ~169-byte stub page (no CAPTCHA to solve). The fix that works: attach to the user's real
  Chrome over CDP (no automation fingerprints), plus a retry-until-rendered loop for the
  occasional IP-throttled stub. MakeMyTrip results are read from the page's embedded JSON-LD
  (`ItemList` of hotels with name, area, exact Haram distance, per-night price, link), which
  is far more reliable than scraping its hashed-class DOM; guest rating/reviews/free-cancel
  are enriched from the DOM by hotel name. Booking exposes distance as "from centre", which
  for Makkah/Madinah equals the mosque precinct (verified against known hotel distances).
- **Site layout drift** will periodically break a module. Mitigation: site-specific error
  messages + snapshot tests make it quick to identify and update the affected module.
- **Currency consistency:** Makkah/Madinah hotels may be priced in SAR or INR depending on
  each site's currency setting. To keep prices comparable across both sites and clear for
  the customer, the tool forces both sites to a single currency (**INR by default**,
  configurable). The WhatsApp message states the currency.
- **Terms of service:** the tool reads public search results like a browsing customer and
  does not book or scrape at scale; intended for the agent's own customer lookups.
