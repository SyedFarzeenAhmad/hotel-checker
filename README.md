# Hotel Checker — Makkah & Madinah

Finds available hotels and prices on **Booking.com** and **MakeMyTrip** for a
customer's trip, and produces a **WhatsApp-ready text block** of the best matches
— sorted by distance from the holy mosque, price, or rating.

## What you need

- **Google Chrome** installed (the tool uses your real Chrome so the travel sites
  treat it as a normal visitor).
- Python (already set up in this folder).

## First-time setup (only once)

Double-click **`setup.bat`** and wait until it says *"Setup complete"*.
(This was already done during installation; you only need it again if you move the
folder to a new computer.)

## Daily use

1. Double-click **`run_hotel_checker.bat`**.
   - A Chrome window opens (a dedicated one — your normal Chrome is untouched).
   - A small **Hotel Checker** window opens.
2. In the Hotel Checker window, fill in:
   - **City** — Makkah or Madinah
   - **Check-in / Check-out** — dates as `YYYY-MM-DD` (e.g. `2026-07-10`)
   - **Guests**, **Budget per night (INR)**
   - **Sort by** — Distance from mosque / Price / Rating
3. Click **Search** and watch the Chrome window do the work.
   - **If a site shows a CAPTCHA or login**, solve it in the Chrome window, then
     click **"I solved it — Continue"** in the Hotel Checker window.
4. When it finishes, click **"Copy for WhatsApp"** and paste the message to your
   customer.

## Good to know

- **Prices are indicative** — always confirm the final price at booking time. The
  message includes the date the prices were seen.
- If one site fails to load, you still get results from the other (the window tells
  you which one was skipped).
- Distance for Makkah is measured to **Masjid al-Haram**; for Madinah, to
  **Masjid an-Nabawi**.
- A log of each run is saved to `hotel_checker.log` (useful if something breaks).

## If something stops working

Travel sites change their pages from time to time, which can break reading one
site's results. The error message names the site that needs updating. Share the
`hotel_checker.log` file and which site failed.
