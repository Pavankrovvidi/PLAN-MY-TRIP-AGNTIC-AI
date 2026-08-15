import re

from agents.city_data import get_city_name
from agents.scraper import BROWSER_LIMIT, BrowserSession, cleanup_times

AGENT_NAME = "Train Browser Agent (Playwright)"

RAILYATRI_URL = (
    "https://www.railyatri.in/train-between-stations"
    "?from_name={f}&to_name={t}"
)

# railyatri autocomplete uses different station names for some cities
STATION_ALIASES = {
    "bangalore": "Bengaluru",
    "bengaluru": "Bengaluru",
    "bombay": "Mumbai",
    "kochi": "Kochi",
    "cochin": "Kochi",
    "mangalore": "Mangaluru",
    "madras": "Chennai",
    "calcutta": "Kolkata",
    "vijayawada": "Vijayawada",
    "tirupati": "Tirupati",
    "bhubaneswar": "Bhubaneswar",
}

TRAIN_BLOCK_RE = re.compile(r"(?m)^(\d{4,5})\s+(.+?)\nTime Table")


def _search_name(city):
    canonical = get_city_name(city)
    return STATION_ALIASES.get((city or "").strip().lower(), canonical)


def parse_trains(body):
    """Parse Railyatri train-list body into structured trains."""
    matches = list(TRAIN_BLOCK_RE.finditer(body))
    trains = []
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(body)
        block = body[m.end():end]
        no = m.group(1)
        name = m.group(2).strip()

        dep = re.search(r"^\s*([A-Z0-9]+),\s*(\d{1,2}:\d{2})", block, re.M)
        dep_code, dep_time = (dep.group(1), dep.group(2)) if dep else ("", "")

        arrs = re.findall(r"(\d{1,2}:\d{2}),\s*([A-Z0-9]+)", block)
        arr_time, arr_code = (arrs[-1][0], arrs[-1][1]) if arrs else ("", "")

        dur_m = re.search(r"(\d+\s*h\s*\d*\s*m?)", block)
        halts_m = re.search(r"(\d+)\s*halts", block)
        dist_m = re.search(r"([\d,]+)\s*kms", block)

        cls_prices = re.findall(r"^\s*([A-Z]{1,3})\s*\n\s*(\d{3,6})\s*\n\s*([^\n]+)", block, re.M)
        classes = [
            {"class": c, "price": int(p), "avail": a.strip()}
            for c, p, a in cls_prices if int(p) > 0
        ]

        trains.append({
            "train_no": no,
            "train_name": name,
            "departure": dep_time,
            "arrival": arr_time,
            "duration": cleanup_times(dur_m.group(1)) if dur_m else "—",
            "halts": int(halts_m.group(1)) if halts_m else 0,
            "distance_km": dist_m.group(1) if dist_m else "",
            "from_code": dep_code,
            "to_code": arr_code,
            "classes": classes,
            "price": min(c["price"] for c in classes) if classes else None,
        })
    return trains


def search_trains_browser(from_city, to_city, date, headless=True):
    from_name = _search_name(from_city)
    to_name = _search_name(to_city)
    if not from_name or not to_name:
        return None

    target = RAILYATRI_URL.format(f=from_name, t=to_name)

    session = None
    with BROWSER_LIMIT:
        try:
            session = BrowserSession(headless=headless)
            page = session.page
            if not session.goto(target):
                return {"error": "Could not reach Railyatri."}

            src = page.locator("#source_route")
            dst = page.locator("#destination_route")
            if src.count():
                if not session.autocomplete_select(src, from_name, from_name):
                    return None
            if dst.count():
                if not session.autocomplete_select(dst, to_name, to_name):
                    return None

            try:
                page.locator("button", has_text="SEARCH TRAINS").first.click(timeout=6000)
            except Exception:
                try:
                    page.get_by_text("SEARCH TRAINS", exact=True).first.click(timeout=4000)
                except Exception:
                    return None
            session.delay(1, 2)

            # wait for the train list
            body = ""
            for _ in range(20):
                session.delay(0.8, 1.4)
                body = session.body()
                if "Time Table" in body or "trains on or near this route" in body:
                    break

            trains = parse_trains(body)
            if not trains:
                if session.blocked("not a robot", "captcha", "unusual traffic"):
                    return {"error": "Railyatri blocked automated access."}
                if "no train" in body.lower() or "0 trains" in body.lower():
                    return {"empty": True, "message": "No trains found between these stations."}
                return None
        except Exception as e:
            return {"error": str(e)[:300]}
        finally:
            if session:
                session.close()

    for t in trains:
        t.setdefault("from", from_name)
        t.setdefault("to", to_name)
        t.setdefault("date", date)
        t.setdefault("available", True)
    trains.sort(key=lambda t: t["price"] if t["price"] else 10 ** 9)
    return {
        "agent": AGENT_NAME,
        "source": "Live browser scraping (Playwright) · Railyatri / IRCTC partner",
        "from": from_name,
        "to": to_name,
        "date": date,
        "trains": trains,
        "best": trains[0] if trains else None,
        "count": len(trains),
    }
