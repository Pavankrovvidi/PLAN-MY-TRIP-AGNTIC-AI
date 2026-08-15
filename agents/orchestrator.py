from concurrent.futures import ThreadPoolExecutor

from agents.bus_agent import get_buses
from agents.city_data import get_city_code, get_city_name
from agents.flight_agent import get_flights
from agents.food_agent import FoodAgent
from agents.hotel_agent import HotelAgent
from agents.taxi_agent import get_taxi
from agents.train_agent import get_trains


class TripPlanner:
    """Master orchestrator agent that coordinates all 6 agents in parallel."""

    def __init__(self):
        self.hotel_agent = HotelAgent()
        self.food_agent = FoodAgent()

    def plan(self, from_city, to_city, date, use_browser=False):
        from_code = get_city_code(from_city)
        to_code = get_city_code(to_city)
        from_name = get_city_name(from_city)
        to_name = get_city_name(to_city)

        if not from_code or not to_code:
            return {
                "success": False,
                "error": f"City not found. Please check spelling. Examples: Visakhapatnam, Hyderabad, Delhi, Mumbai, Chennai, Bangalore...",
            }

        with ThreadPoolExecutor(max_workers=6) as ex:
            flight_fut = ex.submit(get_flights, from_name, to_name, date, use_browser)
            hotel_fut = ex.submit(self.hotel_agent.search, to_name, use_browser)
            food_fut = ex.submit(self.food_agent.search, to_name, use_browser)
            train_fut = ex.submit(get_trains, from_name, to_name, date, use_browser)
            bus_fut = ex.submit(get_buses, from_name, to_name, date, use_browser)
            taxi_fut = ex.submit(get_taxi, from_name, to_name)

            results = {
                "flights": flight_fut.result(),
                "hotels": hotel_fut.result(),
                "food": food_fut.result(),
                "trains": train_fut.result(),
                "buses": bus_fut.result(),
                "taxi": taxi_fut.result(),
            }

        results["success"] = True
        results["from"] = from_name
        results["to"] = to_name
        results["from_code"] = from_code
        results["to_code"] = to_code
        results["date"] = date
        results["browser_search"] = use_browser
        return results


def plan_trip(from_city, to_city, date, use_browser=False):
    return TripPlanner().plan(from_city, to_city, date, use_browser)
