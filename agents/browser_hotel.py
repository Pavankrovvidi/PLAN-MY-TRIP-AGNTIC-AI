import re
import urllib.parse

from agents.city_data import get_city_name
from agents.scraper import BROWSER_LIMIT, BrowserSession

AGENT_NAME = "Hotel Browser Agent (Playwright)"

GOOGLE_HOTELS_URL = (
    "https://www.google.com/travel/hotels?hl=en&q=hotels+in+{city}"
)


def _tier(price):
    if price is None:
        return "mid"
    if price < 3000:
        return "cheap"
    if price < 8000:
        return "mid"
    return "luxury"


def parse_hotel_card(text):
    """Parse a Google Travel hotel card's inner text."""
    price = None
    m = re.search(r"₹\s*([\d,]+)", text)
    if m:
        price = int(m.group(1).replace(",", ""))

    rating = None
    m = re.search(r"([\d.]+)/5", text)
    if m:
        try:
            rating = float(m.group(1))
        except Exception:
            rating = None

    reviews = ""
    m = re.search(r"\(([\d.,K]+)\)", text)
    if m:
        reviews = m.group(1)

    star = 0
    m = re.search(r"(\d+)-star", text)
    if m:
        star = int(m.group(1))

    site = ""
    m = re.search(r"(Booking\.com|MakeMyTrip|Goibibo|Agoda|OYO|Expedia|Cleartrip|Trip\.com|Yatra|ixigo)", text)
    if m:
        site = m.group(1)

    lines = [ln.strip() for ln in text.split("\n") if ln.strip()]
    name = lines[0] if lines else ""

    amenities = []
    for ln in lines:
        if any(k in ln for k in ["Free", "Parking", "WiFi", "Wifi", "Spa", "Pool", "Breakfast", "Cancellation", "Airport", "Gym", "Restaurant", "Bar", "Shuttle", "Room"]):
            amenities.append(ln)
    amenities = list(dict.fromkeys(amenities))[:5]

    return {
        "name": name,
        "price_per_night": price,
        "rating": rating,
        "reviews": reviews,
        "star": star,
        "booking_site": site,
        "amenities": amenities,
    }


def _collect_hotel_texts(session):
    page = session.page
    texts = []
    seen_names = set()
    # hotel cards: li items (Google Travel renders hotels as li/div list)
    candidates = []
    try:
        candidates += page.query_selector_all("li")
    except Exception:
        pass
    try:
        candidates += page.query_selector_all("a[href*='/hotels/']")
    except Exception:
        pass

    for el in candidates:
        try:
            t = el.inner_text()
        except Exception:
            continue
        if "₹" not in t or "/5" not in t:
            continue
        first = (t.split("\n")[0] or "").strip()
        if not first or first in seen_names:
            continue
        seen_names.add(first)
        texts.append(t)
        if len(texts) >= 20:
            break
    return texts


def search_hotels_browser(city, headless=True):
    city_name = get_city_name(city)
    if not city_name:
        return None

    target = GOOGLE_HOTELS_URL.format(city=urllib.parse.quote(city_name))

    session = None
    hotels = []
    with BROWSER_LIMIT:
        try:
            session = BrowserSession(headless=headless)
            page = session.page
            if not session.goto(target):
                return {"error": "Could not reach Google Travel Hotels."}
            session.scroll_to_load(3)

            if session.blocked("unusual traffic", "not a robot", "captcha", "verify you are human"):
                return {"error": "Google blocked automated access (CAPTCHA)."}

            raw = _collect_hotel_texts(session)
            for t in raw:
                h = parse_hotel_card(t)
                if h and h["price_per_night"]:
                    hotels.append(h)
        except Exception as e:
            return {"error": str(e)[:300]}
        finally:
            if session:
                session.close()

    if not hotels:
        return None

    # dedupe by name
    unique = []
    seen = set()
    for h in hotels:
        key = h["name"]
        if key in seen:
            continue
        seen.add(key)
        h["tier"] = _tier(h["price_per_night"])
        h.setdefault("location", f"{city_name} city centre")
        h.setdefault("booked_out", False)
        unique.append(h)
    unique.sort(key=lambda h: h["price_per_night"])

    groups = {"cheap": [], "mid": [], "luxury": []}
    for h in unique:
        groups[h["tier"]].append(h)

    return {
        "agent": AGENT_NAME,
        "source": "Live browser scraping (Playwright) · Google Travel Hotels",
        "city": city_name,
        "total_hotels": len(unique),
        "sub_agents": [
            {"sub_agent": "Budget Hotel Sub-Agent", "tier": "cheap",
             "description": "Cheapest budget-friendly hotels with high ratings", "hotels": groups["cheap"][:5]},
            {"sub_agent": "Mid-Range Hotel Sub-Agent", "tier": "mid",
             "description": "Mid-range comfortable hotels", "hotels": groups["mid"][:5]},
            {"sub_agent": "Luxury Hotel Sub-Agent", "tier": "luxury",
             "description": "Luxury 5-star premium hotels", "hotels": groups["luxury"][:5]},
        ],
    }
