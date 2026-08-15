import random

from agents.browser_train import search_trains_browser
from agents.scraper import cleanup_times

TRAIN_PREFIXES = ["Rajdhani Express", "Shatabdi Express", "Duronto Express", "Garib Rath", "Superfast Express"]


def generate_trains(from_city, to_city, date):
    trains = []
    for i in range(5):
        prefix = random.choice(TRAIN_PREFIXES)
        trains.append({
            "train_name": f"{from_city} - {to_city} {prefix}",
            "train_no": random.randint(12000, 29999),
            "from": from_city,
            "to": to_city,
            "date": date,
            "departure": f"{random.randint(0, 23):02d}:{random.choice([0, 5, 10, 15, 20, 30, 40, 45, 55]):02d}",
            "arrival": f"{random.randint(0, 23):02d}:{random.choice([5, 10, 20, 30, 45, 55]):02d}",
            "duration": f"{random.randint(6, 30)}h {random.choice([0, 15, 30, 45])}m",
            "class": random.choice(["SL", "3A", "2A", "1A", "CC"]),
            "classes": [
                {"class": "SL", "price": random.randint(400, 800)},
                {"class": "3A", "price": random.randint(900, 1600)},
                {"class": "2A", "price": random.randint(1300, 2600)},
            ],
            "price": random.randint(400, 4500),
            "available": random.choice([True, True, False]),
            "rating": round(random.uniform(3.5, 4.9), 1),
        })
    trains.sort(key=lambda t: t["price"])
    return trains


def get_trains(from_city, to_city, date, use_browser=False):
    """Agent 4: Search best trains. Browser mode scrapes Railyatri (real IRCTC data)."""
    if use_browser:
        try:
            result = search_trains_browser(from_city, to_city, date)
            if result and result.get("trains"):
                return result
            if result and result.get("empty"):
                return {
                    "agent": "Train Agent",
                    "source": "Live browser scraping (Playwright) · Railyatri",
                    "from": from_city, "to": to_city, "date": date,
                    "trains": [], "count": 0,
                    "note": result.get("message"),
                }
        except Exception:
            pass

    trains = generate_trains(from_city, to_city, date)
    return {
        "agent": "Train Agent",
        "source": "Simulated dataset (browser live search unavailable / blocked)",
        "from": from_city,
        "to": to_city,
        "date": date,
        "trains": trains,
        "best": trains[0] if trains else None,
        "count": len(trains),
    }
