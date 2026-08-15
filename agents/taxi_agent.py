import random

WEEKDAY_FARE = {
    "monday": 1.0, "tuesday": 0.95, "wednesday": 0.92,
    "thursday": 1.05, "friday": 1.15, "saturday": 1.2, "sunday": 1.25,
}

BASE_TAXI = 1500
PER_KM = 11


def get_taxi(from_city, to_city):
    """Bonus: estimate cab fare between two cities."""
    dist = random.randint(150, 1400)
    fare = BASE_TAXI + dist * PER_KM
    return {
        "agent": "Taxi Agent",
        "from": from_city,
        "to": to_city,
        "distance_km": dist,
        "est_fare": round(fare, 0),
        "duration_hours": round(dist / 60, 1),
    }
