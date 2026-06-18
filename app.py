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
    filename="hotel_checker.log", level=logging.INFO, encoding="utf-8",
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
        root.title("Hotel Checker - Makkah & Madinah")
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

        self.continue_btn = ttk.Button(r, text="I solved it - Continue",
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
                    self.q.put(("status", f"Searching {site_name}..."))
                    try:
                        if session.is_blocked():
                            self._wait_for_user(site_name)
                        all_results += site_search(request, session.page)
                    except Exception:
                        log.exception("Search failed on %s", site_name)
                        errors.append(site_name)
                        self.q.put(("status", f"{site_name} failed - continuing."))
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
        self.q.put(("status", f"Resuming {site_name}..."))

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
                    note = f"Done - {n} hotels."
                    if errors:
                        note += f" (couldn't read: {', '.join(errors)})"
                    self.status.config(text=note)
                    self.copy_btn.config(state="normal")
                    self.search_btn.config(state="normal")
                elif kind == "fatal":
                    self.continue_btn.grid_remove()
                    messagebox.showerror("Something went wrong", payload)
                    self.status.config(text="Failed - see hotel_checker.log")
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
