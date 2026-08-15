# ✈️ Angetic AI — Plan My Trip

A multi-agent travel planning web app built with **Flask**.

## Architecture (6 AI agents running in parallel)

| Agent | What it does |
|-------|--------------|
| 1. **Flight Agent** | Latest flights for your date — live scraping of Google Flights via **Playwright** (falls back to simulated data if blocked) |
| 2. **Hotel Agent** | Best hotels → 3 sub-agents: Budget / Mid-range / Luxury |
| 3. **Food Agent** | Best restaurants (Zomato & Swiggy style) → 3 sub-agents: Veg / Non-veg / Street food |
| 4. **Train Agent** | Best trains on the route |
| 5. **Bus Agent** | Best buses on the route |
| 6. **Taxi Agent** | Cab fare estimate (bonus) |

## Run locally

```bash
pip install -r requirements.txt
python -m playwright install chromium   # only if you want live flight scraping
python app.py
# open http://127.0.0.1:5000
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
  orchestrator.py      # master agent (parallel execution)
  flight_agent.py      # agent 1
  hotel_agent.py       # agent 2 (+ 3 sub-agents)
  food_agent.py        # agent 3 (+ 3 sub-agents)
  train_agent.py       # agent 4
  bus_agent.py         # agent 5
  taxi_agent.py        # agent 6
  browser_agent.py     # Playwright Google Flights scraper
  city_data.py         # city/code lookup
templates/index.html   # frontend
render.yaml            # Render blueprint config
```
