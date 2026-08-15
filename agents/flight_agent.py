import random

from agents.browser_agent import PLAYWRIGHT_AVAILABLE, search_flights_browser
from agents.city_data import AIRLINES, generate_flights

AGENT_NAME = "Flight Agent"


def get_flights(from_city, to_city, date, use_browser=False):
    """Agent 1: Search latest flight details for the trip.

    When use_browser is True, first tries live scraping via Playwright
    (Google Flights); falls back to generated data on any failure.
    """
    if use_browser and PLAYWRIGHT_AVAILABLE:
        try:
            result = search_flights_browser(from_city, to_city, date)
            if result and result.get("flights"):
                return result
            if result and result.get("empty"):
                return {
                    "agent": AGENT_NAME,
                    "source": "Live browser scraping (Playwright) · Google Flights",
                    "from": from_city,
                    "to": to_city,
                    "date": date,
                    "flights": [],
                    "count": 0,
                    "note": result.get("message"),
                }
        except Exception:
            pass

    flights = generate_flights(from_city, to_city, date)
    return {
        "agent": AGENT_NAME,
        "source": "Simulated dataset (browser live search unavailable / failed)",
        "from": from_city,
        "to": to_city,
        "date": date,
        "flights": flights,
        "best_deal": flights[0] if flights else None,
        "count": len(flights),
    }


def get_best_flight(flights_result):
    if not flights_result or not flights_result.get("flights"):
        return None
    return flights_result["flights"][0]
