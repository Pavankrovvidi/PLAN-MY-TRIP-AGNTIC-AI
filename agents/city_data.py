import random
import urllib.parse

import requests

# Public datasets + live APIs used by agents
CITY_CODES = {
    "visakhapatnam": ("VTZ", "Visakhapatnam"),
    "hyderabad": ("HYD", "Hyderabad"),
    "delhi": ("DEL", "Delhi"),
    "mumbai": ("BOM", "Mumbai"),
    "bangalore": ("BLR", "Bengaluru"),
    "bengaluru": ("BLR", "Bengaluru"),
    "chennai": ("MAA", "Chennai"),
    "kolkata": ("CCU", "Kolkata"),
    "pune": ("PNQ", "Pune"),
    "goa": ("GOI", "Goa"),
    "kerala": ("COK", "Kochi"),
    "jaipur": ("JAI", "Jaipur"),
    "ahmedabad": ("AMD", "Ahmedabad"),
    "vijayawada": ("VGA", "Vijayawada"),
    "coimbatore": ("CJB", "Coimbatore"),
    "kochi": ("COK", "Kochi"),
    "kozhikode": ("CCJ", "Kozhikode"),
    "trivandrum": ("TRV", "Trivandrum"),
    "varanasi": ("VNS", "Varanasi"),
    "amritsar": ("ATQ", "Amritsar"),
    "lucknow": ("LKO", "Lucknow"),
    "kanpur": ("KNU", "Kanpur"),
    "nagpur": ("NAG", "Nagpur"),
    "indore": ("IDR", "Indore"),
    "surat": ("STV", "Surat"),
    "patna": ("PAT", "Patna"),
    "ranchi": ("IXR", "Ranchi"),
    "bhubaneswar": ("BBI", "Bhubaneswar"),
    "guwahati": ("GAU", "Guwahati"),
    "agra": ("AGR", "Agra"),
    "udaipur": ("UDR", "Udaipur"),
    "dehradun": ("DED", "Dehradun"),
    "srinagar": ("SXR", "Srinagar"),
    "mysore": ("MYQ", "Mysore"),
    "tirupati": ("TIR", "Tirupati"),
    "rajahmundry": ("RJA", "Rajahmundry"),
    "tiruchirappalli": ("TRZ", "Tiruchirappalli"),
}

CITY_CODES_ALIASES = {
    "hyd": "hyderabad",
    "viza": "visakhapatnam",
    "vizag": "visakhapatnam",
    "bang": "bangalore",
    "chen": "chennai",
    "bombay": "mumbai",
    "beng": "bangalore",
}


def normalize_city(name):
    if not name:
        return None
    key = name.strip().lower()
    key = CITY_CODES_ALIASES.get(key, key)
    if key in CITY_CODES:
        return CITY_CODES[key]
    # try contains match
    for city, val in CITY_CODES.items():
        if city in key or key in city:
            return val
    return None


def get_city_code(name):
    val = normalize_city(name)
    return val[0] if val else None


def get_city_name(name):
    val = normalize_city(name)
    return val[1] if val else (name.title() if name else "")


AIRLINES = [
    "IndiGo", "Air India", "SpiceJet", "Akasa Air", "Vistara",
    "AirAsia India", "GoFirst", "Air India Express",
]


def generate_flights(from_city, to_city, date):
    flights = []
    for i in range(6):
        hr = random.randint(0, 20)
        min_ = random.choice([0, 15, 30, 45])
        duration = random.randint(1, 4)
        price = random.randint(2500, 14500)
        airline = random.choice(AIRLINES)
        flights.append({
            "airline": airline,
            "flight_no": f"{airline[:2].upper()}{random.randint(100, 999)}",
            "from": from_city,
            "to": to_city,
            "date": date,
            "departure": f"{hr:02d}:{min_:02d}",
            "arrival": f"{(hr + duration) % 24:02d}:{min_:02d}",
            "duration": f"{duration}h {random.choice([0, 30])}m",
            "price": price,
            "stops": random.choice([0, 0, 0, 1]),
            "seats_left": random.randint(0, 40),
        })
    flights.sort(key=lambda f: f["price"])
    return flights


def search_live_flights(from_city, to_city, date, api_key=None):
    """Try a free/public flight API first, fall back to generated data."""
    if api_key:
        try:
            url = "https://api.flightapi.io/onewaytrip"
            params = {
                "apiKey": api_key,
                "departureAirport": from_city,
                "arrivalAirport": to_city,
                "date": date,
                "adults": 1,
                "currency": "INR",
            }
            r = requests.get(url, params=params, timeout=10)
            if r.status_code == 200:
                return r.json()
        except Exception:
            pass
    return None
