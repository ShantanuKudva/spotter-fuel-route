# Fuel route planner

Give it a start and finish in the USA. It returns the route, where to buy fuel so the trip is as cheap as possible, and the total fuel cost. The truck has a 500-mile range and does 10 miles per gallon.

## Run

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python manage.py runserver
```

```
GET http://127.0.0.1:8000/api/route/?start=New York, NY&finish=Los Angeles, CA
```

The response has `distance_miles`, `total_fuel_cost`, `fuel_stops` (station, price, gallons, cost) and `route` points. Open `map_url` from the response to see it on a map.

## Files

- `views.py`: the API. Geocode, route, find stations, plan, respond.
- `optimizer.py`: picks the fuel stops.
- `map.html`: draws the route and stops.
- `load_stations.py`: one-time script that adds coordinates to the CSV.
- `settings.py`, `urls.py`, `manage.py`: minimal Django setup.

## How it works

1. **Places to coordinates.** Nominatim (OpenStreetMap, free), restricted to the USA.
2. **Route.** One call to OSRM's free public server gives the road distance and the route's shape.
3. **Stations near the route.** Walk along the route and collect truck stops within 10 miles, noting how far along the route each one is. Stations are grouped into a coarse grid when the server starts, so each point on the route only checks nearby stations.
4. **Where to stop** (`optimizer.py`). Start with a full tank. At each stop: if a cheaper station is within 500 miles, buy just enough to reach it. If the finish is within 500 miles, buy just enough to finish. Otherwise fill up and go to the cheapest station in range. This gives the cheapest plan for those stations.

Three external calls per request, and a repeated request makes none because results are cached.

## Station coordinates

The CSV has city and state but no coordinates. `python load_stations.py <census file>` matches each city against the US Census list of towns and saves `stations.json`, which is committed. About 6,300 US stations get a location (the town's centre point). Canadian rows and towns that don't match are skipped.

## Tests

```bash
python -m unittest tests
```
