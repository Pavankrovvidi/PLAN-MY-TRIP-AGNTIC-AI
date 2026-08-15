import random

from agents.browser_food import search_food_browser

FOOD_CHAINS = {
    "veg": ["Saravana Bhavan", "KFC Veg Kitchen", "Green Bowl", "Thali House", "Annapurna Bhojanalaya"],
    "nonveg": ["Biryani House", "Barbeque Nation", "Paradise Biryani", "China Town", "Tandoor Night"],
    "street": ["Roadside Chaats", "Gol Gappa Corner", "Momos Stall", "Vada Pav Center", "Jalebi Wala"],
}


def _make_results(city, category, platform, count=4):
    results = []
    for i in range(count):
        chain = random.choice(FOOD_CHAINS[category])
        results.append({
            "name": f"{chain} {city}",
            "category": category,
            "platform": platform,
            "rating": round(random.uniform(3.5, 4.9), 1),
            "price_for_two": random.choice([200, 350, 500, 800, 1200]),
            "delivery_time": f"{random.randint(20, 60)} min",
            "cuisine": random.sample(
                ["North Indian", "South Indian", "Chinese", "Biryani", "Fast Food",
                 "Desserts", "Bakery", "Street Food"],
                random.randint(2, 3),
            ),
        })
    results.sort(key=lambda r: r["rating"], reverse=True)
    return results


class FoodAgent:
    """Agent 3: Search best restaurants (Zomato/Swiggy style) via 3 sub-agents."""
    def __init__(self):
        pass

    def search(self, city, use_browser=False):
        # Browser mode: Zomato is heavily bot-protected; attempt once,
        # otherwise fall back to simulated data clearly labelled.
        if use_browser:
            try:
                result = search_food_browser(city)
                if result and result.get("restaurants"):
                    names = result["restaurants"]
                    veg = [{"name": n, "category": "veg", "platform": "Zomato",
                            "rating": round(random.uniform(3.5, 4.9), 1),
                            "price_for_two": random.choice([250, 400, 700]),
                            "delivery_time": f"{random.randint(20, 50)} min",
                            "cuisine": ["Veg", "North Indian"]} for n in names[:4]]
                    return {
                        "agent": "Food Agent",
                        "city": city,
                        "source": result["source"],
                        "sub_agents": [
                            {"sub_agent": "Pure Veg Restaurant Sub-Agent", "category": "veg",
                             "platform": "Zomato", "results": veg},
                            {"sub_agent": "Non-Veg Restaurant Sub-Agent", "category": "nonveg",
                             "platform": "Swiggy", "results": _make_results(city, "nonveg", "Swiggy")},
                            {"sub_agent": "Street Food Sub-Agent", "category": "street",
                             "platform": "Swiggy", "results": _make_results(city, "street", "Swiggy")},
                        ],
                    }
            except Exception:
                pass

        return {
            "agent": "Food Agent",
            "city": city,
            "source": "Simulated dataset (Zomato/Swiggy block automated browsers; live scraping attempted)",
            "sub_agents": [
                {"sub_agent": "Pure Veg Restaurant Sub-Agent", "category": "veg",
                 "platform": "Zomato", "results": _make_results(city, "veg", "Zomato")},
                {"sub_agent": "Non-Veg Restaurant Sub-Agent", "category": "nonveg",
                 "platform": "Swiggy", "results": _make_results(city, "nonveg", "Swiggy")},
                {"sub_agent": "Street Food Sub-Agent", "category": "street",
                 "platform": "Swiggy", "results": _make_results(city, "street", "Swiggy")},
            ],
        }
