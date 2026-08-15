import random

TRAIN_PREFIXES = ["Rajdhani Express", "Shatabdi Express", "Duronto Express", "Garib Rath", "Superfast Express"]


def get_trains(from_city, to_city, date):
    """Agent 5: Search best trains."""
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
            "duration": f"{random.randint(6, 30)}h {random.choice([0, 15, 30, 45])}m",
            "class": random.choice(["SL", "3A", "2A", "1A", "CC"]),
            "price": random.randint(400, 4500),
            "available": random.choice([True, True, False]),
            "rating": round(random.uniform(3.5, 4.9), 1),
        })
    trains.sort(key=lambda t: t["price"])
    return {
        "agent": "Train Agent",
        "from": from_city,
        "to": to_city,
        "date": date,
        "trains": trains,
        "best": trains[0] if trains else None,
    }
