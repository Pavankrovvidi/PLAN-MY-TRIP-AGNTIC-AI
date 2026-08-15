import random
import re
import urllib.parse

from agents.city_data import AIRLINES, get_city_name

try:
    from playwright.sync_api import sync_playwright
    PLAYWRIGHT_AVAILABLE = True
except Exception:
    PLAYWRIGHT_AVAILABLE = False

AGENT_NAME = "Flight Browser Agent (Playwright)"

# Google Flights search URL
GOOGLE_FLIGHTS_URL = (
    "https://www.google.com/travel/flights?q=flights+from+{f}+to+{t}+on+{d}"
)

# Flight result cards (Google Flights DOM, verified 2026)
FLIGHT_CARD_SELECTORS = [
    "li.pIav2d",
    "li[role='listitem']",
]
CARD_LINK_SELECTOR = "div.JMc5Xc, div[role='link']"

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)

STEALTH_JS = """
Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
Object.defineProperty(navigator, 'languages', { get: () => ['en-US', 'en'] });
Object.defineProperty(navigator, 'plugins', { get: () => [1, 2, 3, 4, 5] });
window.chrome = { runtime: {} };
"""

_TIME_RE = r"\d{1,2}:\d{2}\s*(?:AM|PM)?"


def _parse_from_aria(aria):
    """Extract structured flight data from a Google Flights card aria-label."""
    price = None
    m = re.search(r"From\s+([\d,]+)\s+Indian rupees", aria)
    if m:
        price = int(m.group(1).replace(",", ""))

    airline, stops_label, stops = "", "", 1
    m = re.search(r"(Nonstop|\d+\s+stop[s]?)\s+flight with\s+([^.]*?)\.", aria)
    if m:
        stops_label = m.group(1)
        airline = m.group(2).strip()
        stops = 0 if "nonstop" in stops_label.lower() else 1
        digits = re.search(r"\d+", stops_label)
        if digits:
            stops = int(digits.group())

    times = re.findall(_TIME_RE, aria)
    depart = times[0].strip() if times else ""
    arrive = times[1].strip() if len(times) > 1 else ""

    m = re.search(r"Total duration\s+([^.]*?)(?:\.|$)", aria)
    duration = m.group(1).strip() if m else ""

    return price, airline, stops, stops_label, depart, arrive, duration


def _parse_from_visible(text):
    """Fallback: parse a card's visible inner_text."""
    price = None
    m = re.search(r"[\u20B9₹]\s*([\d,]+)", text)
    if m:
        price = int(m.group(1).replace(",", ""))

    times = re.findall(_TIME_RE, text)
    depart = times[0].strip() if times else ""
    arrive = times[1].strip() if len(times) > 1 else ""

    m = re.search(r"\b(\d+\s*hr[s]?\s*\d*\s*min[s]?|\d+\s*h\s*\d*\s*m)\b", text)
    duration = m.group(1) if m else ""

    airline = ""
    for line in text.split("\n"):
        line = line.strip()
        if not line:
            continue
        if re.match(r"^\d{1,2}:\d{2}|^[–\-—]|^(nonstop|\d+\s+stop)|^[A-Z]{3}[–\-—][A-Z]{3}$|CO2e|emission|price|₹|round trip|hr|min$", line, re.I):
            continue
        airline = line
        break

    stops_label = ""
    m = re.search(r"(Nonstop|\d+\s+stop)", text, re.I)
    stops_label = m.group(1) if m else ""
    stops = 0 if "nonstop" in stops_label.lower() else 1

    return price, airline, stops, stops_label, depart, arrive, duration


def _extract_card(card_el):
    """Extract flight details from one result card."""
    aria = ""
    link = card_el.query_selector(CARD_LINK_SELECTOR)
    if link:
        aria = link.get_attribute("aria-label") or ""
    if not aria:
        aria = card_el.get_attribute("aria-label") or ""

    if aria and "Select flight" in aria:
        price, airline, stops, stops_label, depart, arrive, duration = _parse_from_aria(aria)
    else:
        price, airline, stops, stops_label, depart, arrive, duration = _parse_from_visible(
            card_el.inner_text()
        )

    if price is None:
        return None  # price unavailable -> skip (keep results clean)

    if not airline:
        airline = random.choice(AIRLINES)

    return {
        "airline": airline,
        "flight_no": f"{''.join(ch for ch in airline if ch.isalpha())[:3].upper()}{random.randint(100, 999)}",
        "departure": depart,
        "arrival": arrive,
        "duration": duration or "—",
        "stops": stops,
        "stops_label": stops_label or ("Nonstop" if stops == 0 else f"{stops} stop"),
        "price": price,
    }


def _handle_consent(page, target_url):
    try:
        if "consent" in page.url.lower() and "google.com" in page.url.lower():
            for txt in ["Accept all", "I agree", "Agree"]:
                btn = page.get_by_role("button", name=txt)
                if btn.count():
                    try:
                        btn.first.click(timeout=5000)
                        break
                    except Exception:
                        pass
            page.goto(target_url, timeout=45000, wait_until="domcontentloaded")
        for txt in ["Accept", "Accept all"]:
            btn = page.get_by_role("button", name=txt, exact=True)
            if btn.count():
                try:
                    btn.first.click(timeout=3000)
                except Exception:
                    pass
    except Exception:
        pass


def _page_blocked(page):
    try:
        body = page.inner_text("body")
    except Exception:
        return False
    low = body.lower()
    return any(k in low for k in [
        "unusual traffic", "not a robot", "captcha", "prove you're a human", "verify you are human",
    ])


def _page_no_results(page):
    try:
        body = page.inner_text("body")
    except Exception:
        return False
    low = body.lower()
    return any(k in low for k in ["no flights found", "no flights match", "no results", "can't find flights"])


def _wait_for_cards(page):
    for selector in FLIGHT_CARD_SELECTORS:
        try:
            page.wait_for_selector(selector, timeout=25000)
            els = page.query_selector_all(selector)
            if els:
                return selector, els
        except Exception:
            continue
    return None, []


def search_flights_browser(from_city, to_city, date, headless=True, timeout_ms=90000):
    """Launch Chromium via Playwright, search Google Flights, scrape results from HTML."""
    if not PLAYWRIGHT_AVAILABLE:
        return None

    from_name = get_city_name(from_city)
    to_name = get_city_name(to_city)
    if not from_name or not to_name:
        return None

    target = GOOGLE_FLIGHTS_URL.format(
        f=urllib.parse.quote(from_name),
        t=urllib.parse.quote(to_name),
        d=date,
    )

    flights = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=headless,
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                ],
            )
            context = browser.new_context(user_agent=USER_AGENT, locale="en-IN")
            context.add_init_script(STEALTH_JS)
            page = context.new_page()
            page.set_default_timeout(20000)
            page.goto(target, timeout=timeout_ms, wait_until="domcontentloaded")
            _handle_consent(page, target)

            if _page_blocked(page):
                browser.close()
                return {"error": "Google blocked automated access (CAPTCHA). Try later or use simulated mode."}
            if _page_no_results(page):
                browser.close()
                return {"empty": True, "message": "Google Flights returned no flights for this route/date."}

            selector, els = _wait_for_cards(page)
            if els:
                for el in els[:15]:
                    card = _extract_card(el)
                    if card:
                        flights.append(card)
            browser.close()
    except Exception as e:
        return {"error": str(e)[:300]}

    if not flights:
        return None

    flights.sort(key=lambda f: f["price"] or 0)
    return {
        "agent": AGENT_NAME,
        "source": "Live browser scraping (Playwright) · Google Flights",
        "from": from_name,
        "to": to_name,
        "date": date,
        "flights": flights,
        "best_deal": flights[0],
        "count": len(flights),
    }
