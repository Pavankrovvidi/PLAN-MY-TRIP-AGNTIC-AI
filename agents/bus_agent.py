import random

BUS_OPERATORS = ["RedBus", "IntrCity SmartBus", "VRL Travels", "SRS Travels", "Orange Travels", "Neeta Tours"]


def get_buses(from_city, to_city, date):
    """Agent 6: Search best buses."""
    buses = []
    for i in range(5):
        buses.append({
            "operator": random.choice(BUS_OPERATORS),
            "from": from_city,
            "to": to_city,
            "date": date,
            "departure": f"{random.randint(0, 23):02d}:{random.choice([0, 15, 30, 45]):02d}",
            "duration": f"{random.randint(8, 16)}h",
            "bus_type": random.choice(["AC Seater", "AC Sleeper", "Non-AC Sleeper", "Volvo AC", "Electric Bus"]),
            "price": random.randint(600, 2500),
            "seats_left": random.randint(0, 35),
            "rating": round(random.uniform(3.5, 4.8), 1),
            "boarding_point": f"{from_city} Bus Stand",
            "dropping_point": f"{to_city} Bus Stand",
        })
    buses.sort(key=lambda b: b["price"])
    return {
        "agent": "Bus Agent",
        "from": from_city,
        "to": to_city,
        "date": date,
        "buses": buses,
        "best": buses[0] if buses else None,
    }
