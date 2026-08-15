import random

HOTEL_CHAINS = {
    "cheap": ["OYO Rooms", "Treebo Hotels", "FabHotels", "Zostel", "Hotel Comfort Inn"],
    "mid": ["Lemon Tree", "ibis", "Novotel", "Holiday Inn Express", "The Gateway"],
    "luxury": ["Taj", "ITC Hotels", "The Oberoi", "Marriott", "JW Marriott", "Hyatt", "The Leela"],
}


def _make_hotels(city, count, tier):
    hotels = []
    chain_pool = HOTEL_CHAINS[tier]
    rating_lo, rating_hi = {
        "cheap": (3.0, 4.0),
        "mid": (4.0, 4.6),
        "luxury": (4.5, 5.0),
    }[tier]
    price_lo, price_hi = {
        "cheap": (800, 2500),
        "mid": (2800, 7000),
        "luxury": (9000, 35000),
    }[tier]
    for i in range(count):
        chain = random.choice(chain_pool)
        hotels.append({
            "name": f"{chain} {city} {i + 1}",
            "tier": tier,
            "city": city,
            "price_per_night": random.randint(price_lo, price_hi),
            "rating": round(random.uniform(rating_lo, rating_hi), 1),
            "location": f"{random.randint(1, 10)} km from city centre",
            "amenities": random.sample(
                ["Free WiFi", "Breakfast", "AC", "Pool", "Gym", "Restaurant",
                 "Parking", "Spa", "Room Service", "Airport Shuttle", "Bar"],
                random.randint(3, 6),
            ),
            "booked_out": random.choice([False, False, True]),
        })
    hotels.sort(key=lambda h: h["rating"], reverse=True)
    return hotels


class HotelSubAgent:
    def __init__(self, name, tier):
        self.name = name
        self.tier = tier

    def search(self, city):
        hotels = _make_hotels(city, 4, self.tier)
        return {
            "sub_agent": self.name,
            "tier": self.tier,
            "description": {
                "cheap": "Cheapest budget-friendly hotels with high ratings",
                "mid": "Mid-range comfortable hotels",
                "luxury": "Luxury 5-star premium hotels",
            }[self.tier],
            "hotels": hotels,
            "best": hotels[0] if hotels else None,
        }


class HotelAgent:
    """Agent 2: Search best hotels & accommodation, delegates to 3 sub-agents."""
    def __init__(self):
        self.sub_agents = [
            HotelSubAgent("Budget Hotel Sub-Agent", "cheap"),
            HotelSubAgent("Mid-Range Hotel Sub-Agent", "mid"),
            HotelSubAgent("Luxury Hotel Sub-Agent", "luxury"),
        ]

    def search(self, city):
        results = []
        for sa in self.sub_agents:
            results.append(sa.search(city))
        return {
            "agent": "Hotel Agent",
            "city": city,
            "sub_agents": results,
            "total_hotels": sum(len(r["hotels"]) for r in results),
        }
