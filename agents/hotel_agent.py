import random

from agents.browser_hotel import search_hotels_browser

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


def _sub_agents_from_browser(browser_result):
    """Map browser hotel tiers into the same sub-agent shape the UI expects."""
    if not browser_result or not browser_result.get("sub_agents"):
        return None
    subs = []
    for sa in browser_result["sub_agents"]:
        hotels = []
        for h in sa["hotels"]:
            hotels.append({
                "name": h["name"],
                "tier": sa["tier"],
                "city": browser_result["city"],
                "price_per_night": h["price_per_night"],
                "rating": h["rating"] or 4.0,
                "location": h.get("location", browser_result["city"] + " city centre"),
                "amenities": h.get("amenities", []),
                "booked_out": False,
                "booking_site": h.get("booking_site", ""),
                "star": h.get("star", 0),
                "reviews": h.get("reviews", ""),
            })
        subs.append({**sa, "hotels": hotels})
    return subs


class HotelAgent:
    """Agent 2: Search best hotels & accommodation, delegates to 3 sub-agents."""
    def __init__(self):
        pass

    def search(self, city, use_browser=False):
        if use_browser:
            try:
                result = search_hotels_browser(city)
                subs = _sub_agents_from_browser(result) if result else None
                if subs:
                    return {
                        "agent": "Hotel Agent",
                        "city": result["city"],
                        "source": result["source"],
                        "sub_agents": subs,
                        "total_hotels": result.get("total_hotels", 0),
                    }
            except Exception:
                pass

        return {
            "agent": "Hotel Agent",
            "city": city,
            "source": "Simulated dataset (browser live search unavailable / blocked)",
            "sub_agents": [
                {"sub_agent": "Budget Hotel Sub-Agent", "tier": "cheap",
                 "description": "Cheapest budget-friendly hotels with high ratings",
                 "hotels": _make_hotels(city, 4, "cheap")},
                {"sub_agent": "Mid-Range Hotel Sub-Agent", "tier": "mid",
                 "description": "Mid-range comfortable hotels",
                 "hotels": _make_hotels(city, 4, "mid")},
                {"sub_agent": "Luxury Hotel Sub-Agent", "tier": "luxury",
                 "description": "Luxury 5-star premium hotels",
                 "hotels": _make_hotels(city, 4, "luxury")},
            ],
            "total_hotels": 12,
        }
