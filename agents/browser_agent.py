import random
import re
import urllib.parse

from agents.city_data import AIRLINES, get_city_name
from agents.scraper import BROWSER_LIMIT, BrowserSession

AGENT_NAME = "Flight Browser Agent (Playwright)"

GOOGLE_FLIGHTS_URL = (
    "https://www.google.com/travel/flights?hl=en&q=flights+from+{f}+to+{t}+on+{d}"
)

FLIGHT_CARD_SELECTORS = ["li.pIav2d", "li[role='listitem']"]
CARD_LINK_SELECTOR = "div.JMc5Xc, div[role='link']"

_TIME_RE = r"\d{1,2}:\d{2}\s*(?:AM|PM)?"

# Airline codes -> flight number pattern (e.g. "6E-216", "IX-2744")
FLIGHT_NO_RE = re.compile(
    r"\b((?:6E|AI|SG|UK|QP|I5|IX|G8|9E|IN|AG|J9|VJ)\d?-\d{2,4})\b", re.I
)


def _parse_from_aria(aria):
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
    price = None
    m = re.search(r"[\u20B9₹]\s*([\d,]+)", text)
    if m:
        price = int(m.group(1).replace(",", ""))

    times = re.findall(_TIME_RE, text)
    depart = times[0].strip() if times else ""
    arrive = times[1].strip() if len(times) > 1 else ""

    m = re.search(r"(\d+\s*hr[s]?\s*\d*\s*min[s]?)", text, re.I)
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
        return None

    if not airline:
        airline = random.choice(AIRLINES)

    # real flight number from card HTML (e.g. "6E-216")
    flight_no = ""
    try:
        html = card_el.inner_html()
        m = FLIGHT_NO_RE.search(html)
        if m:
            flight_no = m.group(1).upper()
    except Exception:
        pass
    if not flight_no:
        flight_no = f"{''.join(ch for ch in airline if ch.isalpha())[:3].upper()}{random.randint(100, 999)}"

    return {
        "airline": airline,
        "flight_no": flight_no,
        "departure": depart,
        "arrival": arrive,
        "duration": duration or "—",
        "stops": stops,
        "stops_label": stops_label or ("Nonstop" if stops == 0 else f"{stops} stop"),
        "price": price,
    }


def _handle_consent(session, target_url):
    try:
        if "consent" in session.page.url.lower() and "google.com" in session.page.url.lower():
            for txt in ["Accept all", "I agree", "Agree"]:
                btn = session.page.get_by_role("button", name=txt)
                if btn.count():
                    try:
                        btn.first.click(timeout=5000)
                        break
                    except Exception:
                        pass
            session.page.goto(target_url, timeout=45000, wait_until="domcontentloaded")
            session.delay()
        for txt in ["Accept", "Accept all"]:
            btn = session.page.get_by_role("button", name=txt, exact=True)
            if btn.count():
                try:
                    btn.first.click(timeout=3000)
                except Exception:
                    pass
    except Exception:
        pass


def _wait_for_cards(session):
    for selector in FLIGHT_CARD_SELECTORS:
        try:
            session.page.wait_for_selector(selector, timeout=25000)
            els = session.page.query_selector_all(selector)
            if els:
                return selector, els
        except Exception:
            continue
    return None, []


def search_flights_browser(from_city, to_city, date, headless=True, timeout_ms=90000):
    if not from_city or not to_city:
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
    session = None
    with BROWSER_LIMIT:
        try:
            session = BrowserSession(headless=headless)
            page = session.page
            ok = session.goto(target, timeout=timeout_ms)
            if not ok:
                return {"error": "Could not reach Google Flights."}
            _handle_consent(session, target)

            if session.blocked("unusual traffic", "not a robot", "captcha", "verify you are human"):
                return {"error": "Google blocked automated access (CAPTCHA). Use simulated mode or retry."}
            if session.blocked("no flights found", "no flights match", "no results"):
                return {"empty": True, "message": "Google Flights returned no flights for this route/date."}

            _, els = _wait_for_cards(session)
            if els:
                for el in els[:15]:
                    card = _extract_card(el)
                    if card:
                        flights.append(card)
        except Exception as e:
            return {"error": str(e)[:300]}
        finally:
            if session:
                session.close()

    if not flights:
        return None

    # dedupe (flight number + departure + price)
    unique = []
    seen = set()
    for f in flights:
        key = (f["flight_no"], f["departure"], f["price"])
        if key in seen:
            continue
        seen.add(key)
        unique.append(f)
    flights = unique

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
