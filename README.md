# ✈️ Angetic AI — Plan My Trip

A multi-agent travel planning web app built with **Flask**.

## Architecture (6 AI agents running in parallel — all real browsers via Playwright)

| Agent | Live data source (Playwright browser scraping with anti-bot) |
|-------|--------------|
| 1. **Flight Agent** | Google Flights — real flight number, airline, timing, duration, price |
| 2. **Hotel Agent** | Google Travel Hotels — 3 sub-agents (Budget / Mid / Luxury) |
| 3. **Food Agent** | Zomato/Swiggy attempt → simulated fallback (they block automation) |
| 4. **Train Agent** | Railyatri (IRCTC partner) — real train name, number, dep/arr timing, duration, class prices |
| 5. **Bus Agent** | AbhiBus — real operator, timing, duration, price, rating |
| 6. **Taxi Agent** | Cab fare estimate |

Every agent launches a headless Chromium with stealth anti-bot techniques
(webdriver masking, realistic user-agent, human-like delays, retries).
If a site blocks scraping, the agent gracefully falls back to simulated data
and labels the source clearly.

## Run locally

```bash
pip install -r requirements.txt
python -m playwright install chromium   # installs headless Chromium for the browser agents
python app.py
# open http://127.0.0.1:5000
# "Live browser mode" box (checked) scrapes real sites (~40s). Uncheck for instant simulated data.
```

## Deploy to Render (free permanent URL)

1. Push this repo to GitHub.
2. Create a free account at https://render.com (sign in with GitHub).
3. Click **New+ → Blueprint**, connect your GitHub repo.
4. Render reads `render.yaml`, builds the service, and gives you a permanent URL like
   `https://angetic-ai.onrender.com`.

## Project structure

```
app.py                 # Flask entrypoint
agents/
  orchestrator.py      # master agent (parallel browser agents)
  scraper.py           # shared anti-bot Playwright session
  browser_agent.py     # flights · Google Flights
  browser_train.py     # trains · Railyatri
  browser_bus.py       # buses · AbhiBus
  browser_hotel.py     # hotels · Google Travel
  browser_food.py      # food · Zomato (best-effort)
  flight_agent.py      # agent 1 (+ fallback)
  hotel_agent.py       # agent 2 (+ 3 sub-agents)
  food_agent.py        # agent 3 (+ 3 sub-agents)
  train_agent.py       # agent 4 (+ fallback)
  bus_agent.py         # agent 5 (+ fallback)
  taxi_agent.py        # agent 6
  city_data.py         # city/code lookup
templates/index.html   # frontend
render.yaml            # Render blueprint config
```
