import re

from agents.city_data import get_city_name
from agents.scraper import BROWSER_LIMIT, BrowserSession

AGENT_NAME = "Food Browser Agent (Playwright)"

ZOMATO_URL = "https://www.zomato.com/{city}/restaurants"


def parse_restaurants(text):
    """Best-effort parse of restaurant names/ratings from page text."""
    results = []
    for line in text.split("\n"):
        line = line.strip()
        if not line:
            continue
        if len(line) < 4 or len(line) > 60:
            continue
        if re.match(r"^[\W\d_]+$", line):
            continue
        if any(k in line.lower() for k in ["log in", "sign in", "follow", "orders", "rate", "review", "delivery", "dining", "search", "filters", "sort", "₹"]):
            continue
        results.append(line)
    return results[:20]


def search_food_browser(city, category="veg", headless=True):
    city_name = get_city_name(city)
    if not city_name:
        return None

    slug = city_name.lower().replace(" ", "-")
    target = ZOMATO_URL.format(city=slug)

    session = None
    restaurants = []
    with BROWSER_LIMIT:
        try:
            session = BrowserSession(headless=headless)
            page = session.page
            ok = session.goto(target)
            if not ok:
                return {"error": "Could not reach Zomato (site likely blocks automation)."}
            session.delay(2, 3)

            if session.blocked("not a robot", "captcha", "unusual traffic", "verify"):
                return {"error": "Zomato blocked automated access (CAPTCHA)."}

            body = session.body()
            restaurants = parse_restaurants(body)
        except Exception as e:
            return {"error": str(e)[:300]}
        finally:
            if session:
                session.close()

    if not restaurants:
        return None

    return {
        "agent": AGENT_NAME,
        "source": "Live browser scraping (Playwright) · Zomato",
        "city": city_name,
        "category": category,
        "restaurants": restaurants,
    }
