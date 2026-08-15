import re

from agents.city_data import get_city_name
from agents.scraper import BROWSER_LIMIT, BrowserSession

AGENT_NAME = "Bus Browser Agent (Playwright)"

ABHIBUS_URL = "https://www.abhibus.com/"


def parse_bus_card(text):
    lines = [ln.strip() for ln in text.split("\n") if ln.strip()]

    times = re.findall(r"\b([01]?\d:[0-5]\d)\b", text)
    dep, arr = "", ""
    if times:
        dep = times[0]
        if len(times) > 1 and times[1] != dep:
            arr = times[1]

    dur = None
    m = re.search(r"(\d{1,2}h[.:]\d{2}m)", text)
    if m:
        dur = m.group(1).replace(".", " ").replace(":", " ")

    # real fare is the "From ₹..." price (last price before Select Seats)
    price = None
    m = re.search(r"From\s*₹\s*([\d,]+)", text)
    if m:
        price = int(m.group(1).replace(",", ""))
    if price is None:
        prices = [int(p.replace(",", "")) for p in re.findall(r"₹\s*([\d,]+)", text)]
        price = prices[-1] if prices else None

    bus_type = ""
    m = re.search(r"([^\n]*(?:Seater|Sleeper)[^\n]*)", text)
    if m:
        bus_type = m.group(1).strip()

    # operator: first name line after promo / bus-reg line
    REG_RE = re.compile(r"^[A-Z]{2,3}\d{2,3}-[A-Z]{1,2}-\d{3,4}$")
    SKIP_RE = re.compile(
        r"Code:|₹|off\.|\d:\d\d|Seater|Sleeper|Volvo|Photos|Bus details|Select Seats|^From$|Berths|Toilet|Staff|Clean|Trusted|Seats Left|Old|Brand|Safety|Gym|Wifi|Snacks|Water|CCTV"
    )
    operator = ""
    for i, line in enumerate(lines):
        if not line or SKIP_RE.search(line) or re.match(r"^[\d.]+$", line):
            continue
        if REG_RE.match(line):
            operator = lines[i + 1] if i + 1 < len(lines) else ""
            break
        if len(line) >= 3 and not re.match(r"^[A-Z]{3,4}$", line):
            operator = line
            break
    operator = re.sub(r"\bAD\b|New$", "", operator).strip()
    if not operator:
        operator = "Bus Operator"

    rating = None
    m = re.search(r"\n(\d(?:\.\d)?)\n(\d{2,5})\n", text)
    if m:
        try:
            rating = float(m.group(1))
        except Exception:
            rating = None

    seats = None
    m = re.search(r"(\d+)\s*Seats?\s*Left", text, re.I)
    if m:
        seats = int(m.group(1))

    return {
        "operator": operator,
        "bus_type": bus_type,
        "departure": dep,
        "arrival": arr,
        "duration": dur or "—",
        "price": price,
        "rating": rating,
        "seats_left": seats,
    }


def search_buses_browser(from_city, to_city, date, headless=True):
    from_name = get_city_name(from_city)
    to_name = get_city_name(to_city)
    if not from_name or not to_name:
        return None

    session = None
    with BROWSER_LIMIT:
        try:
            session = BrowserSession(headless=headless)
            page = session.page
            if not session.goto(ABHIBUS_URL):
                return {"error": "Could not reach AbhiBus."}

            leaving = page.locator("input[placeholder='Leaving From']")
            going = page.locator("input[placeholder='Going To']")
            if not leaving.count() or not going.count():
                return None

            if not session.autocomplete_select(leaving.first, from_name, from_name):
                return None
            if not session.autocomplete_select(going.first, to_name, to_name):
                return None

            try:
                page.get_by_text("Search", exact=True).first.click(timeout=6000)
            except Exception:
                return None
            session.delay(1, 2)

            body = ""
            for _ in range(25):
                session.delay(0.8, 1.4)
                body = session.body()
                if "Showing" in body or "Buses on this route" in body or "Select Seats" in body:
                    break

            if session.blocked("not a robot", "captcha", "unusual traffic"):
                return {"error": "AbhiBus blocked automated access."}
            if "Showing 0 Buses" in body or "No buses" in body:
                return {"empty": True, "message": "No buses found between these cities."}

            cards = page.query_selector_all("div.card")
            buses = []
            seen = set()
            for card in cards:
                try:
                    t = card.inner_text()
                except Exception:
                    continue
                if "Select Seats" not in t:
                    continue
                bus = parse_bus_card(t)
                if bus and bus["price"]:
                    key = (bus["operator"], bus["departure"], bus["price"])
                    if key not in seen:
                        seen.add(key)
                        buses.append(bus)
                if len(buses) >= 10:
                    break
        except Exception as e:
            return {"error": str(e)[:300]}
        finally:
            if session:
                session.close()

    if not buses:
        return None

    for b in buses:
        b.setdefault("from", from_name)
        b.setdefault("to", to_name)
        b.setdefault("date", date)
    buses.sort(key=lambda b: b["price"] or 10 ** 9)
    return {
        "agent": AGENT_NAME,
        "source": "Live browser scraping (Playwright) · AbhiBus",
        "from": from_name,
        "to": to_name,
        "date": date,
        "buses": buses,
        "best": buses[0],
        "count": len(buses),
    }
