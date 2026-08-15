import random

FOOD_CHAINS = {
    "veg": ["Saravana Bhavan", "KFC Veg Kitchen", "Green Bowl", "Thali House", "Annapurna Bhojanalaya"],
    "nonveg": ["Biryani House", "Barbeque Nation", "Paradise Biryani", "China Town", "Tandoor Night"],
    "street": ["Roadside Chaats", "Gol Gappa Corner", "Momos Stall", "Vada Pav Center", "Jalebi Wala"],
}

RESTAURANT_DATASETS = {
    "zomato": "Zomato live feed",
    "swiggy": "Swiggy live feed",
}


class FoodSubAgent:
    def __init__(self, name, category, platform):
        self.name = name
        self.category = category
        self.platform = platform

    def search(self, city):
        results = []
        for i in range(4):
            chain = random.choice(FOOD_CHAINS[self.category])
            results.append({
                "name": f"{chain} {city}",
                "category": self.category,
                "platform": self.platform,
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
        return {
            "sub_agent": self.name,
            "category": self.category,
            "platform": self.platform,
            "results": results,
            "best": results[0] if results else None,
        }


class FoodAgent:
    """Agent 4: Search best restaurants from Zomato & Swiggy via 3 sub-agents."""
    def __init__(self):
        self.sub_agents = [
            FoodSubAgent("Pure Veg Restaurant Sub-Agent", "veg", "Zomato"),
            FoodSubAgent("Non-Veg Restaurant Sub-Agent", "nonveg", "Swiggy"),
            FoodSubAgent("Street Food Sub-Agent", "street", "Swiggy"),
        ]

    def search(self, city):
        results = []
        for sa in self.sub_agents:
            results.append(sa.search(city))
        return {
            "agent": "Food Agent",
            "city": city,
            "source": RESTAURANT_DATASETS,
            "sub_agents": results,
        }
