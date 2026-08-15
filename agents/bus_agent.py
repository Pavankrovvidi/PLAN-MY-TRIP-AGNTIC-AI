import random

from agents.browser_bus import search_buses_browser

BUS_OPERATORS = ["RedBus", "IntrCity SmartBus", "VRL Travels", "SRS Travels", "Orange Travels", "Neeta Tours"]


def generate_buses(from_city, to_city, date):
    buses = []
    for i in range(5):
        buses.append({
            "operator": random.choice(BUS_OPERATORS),
            "from": from_city,
            "to": to_city,
            "date": date,
            "departure": f"{random.randint(0, 23):02d}:{random.choice([0, 15, 30, 45]):02d}",
            "arrival": f"{random.randint(0, 23):02d}:{random.choice([0, 15, 30, 45]):02d}",
            "duration": f"{random.randint(8, 16)}h",
            "bus_type": random.choice(["AC Seater", "AC Sleeper", "Non-AC Sleeper", "Volvo AC", "Electric Bus"]),
            "price": random.randint(600, 2500),
            "seats_left": random.randint(0, 35),
            "rating": round(random.uniform(3.5, 4.8), 1),
            "boarding_point": f"{from_city} Bus Stand",
            "dropping_point": f"{to_city} Bus Stand",
        })
    buses.sort(key=lambda b: b["price"])
    return buses


def get_buses(from_city, to_city, date, use_browser=False):
    """Agent 5: Search best buses. Browser mode scrapes AbhiBus (real operators/prices)."""
    if use_browser:
        try:
            result = search_buses_browser(from_city, to_city, date)
            if result and result.get("buses"):
                return result
            if result and result.get("empty"):
                return {
                    "agent": "Bus Agent",
                    "source": "Live browser scraping (Playwright) · AbhiBus",
                    "from": from_city, "to": to_city, "date": date,
                    "buses": [], "count": 0,
                    "note": result.get("message"),
                }
        except Exception:
            pass

    buses = generate_buses(from_city, to_city, date)
    return {
        "agent": "Bus Agent",
        "source": "Simulated dataset (browser live search unavailable / blocked)",
        "from": from_city,
        "to": to_city,
        "date": date,
        "buses": buses,
        "best": buses[0] if buses else None,
        "count": len(buses),
    }
