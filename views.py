import json
import math
from functools import lru_cache
from urllib.parse import urlencode

import requests
from django.conf import settings
from django.core.cache import cache
from django.http import JsonResponse
from django.shortcuts import render

from optimizer import plan_stops

HEADERS = {"User-Agent": "fuel-route-assessment"}
CELL = 0.25  # grid cell size in degrees (~17 miles)
CORRIDOR_MILES = 10  # how far off the route a station may be


def miles_between(lat1, lon1, lat2, lon2):
    """Haversine distance in miles."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 7917.6 * math.asin(math.sqrt(a))


def geocode(place):
    """Place name -> (lat, lon), via Nominatim. Cached."""
    key = "geo:" + place.lower()
    if cached := cache.get(key):
        return cached
    r = requests.get(
        "https://nominatim.openstreetmap.org/search",
        params={"q": place, "format": "json", "limit": 1, "countrycodes": "us"},
        headers=HEADERS,
        timeout=10,
    )
    r.raise_for_status()
    if not r.json():
        raise ValueError(f"Could not find '{place}' in the USA")
    point = (float(r.json()[0]["lat"]), float(r.json()[0]["lon"]))
    cache.set(key, point)
    return point


def get_route(start, finish):
    """One OSRM call: returns (distance_miles, [(lat, lon), ...]). Cached."""
    key = f"route:{start}:{finish}"
    if cached := cache.get(key):
        return cached
    url = f"https://router.project-osrm.org/route/v1/driving/{start[1]},{start[0]};{finish[1]},{finish[0]}"
    r = requests.get(url, params={"overview": "full", "geometries": "geojson"}, headers=HEADERS, timeout=20)
    r.raise_for_status()
    route = r.json()["routes"][0]
    result = (route["distance"] / 1609.34, [(lat, lon) for lon, lat in route["geometry"]["coordinates"]])
    cache.set(key, result)
    return result


@lru_cache
def station_grid():
    """Load stations once and bucket them by grid cell for fast lookup."""
    grid = {}
    for s in json.loads(settings.STATIONS_FILE.read_text()):
        grid.setdefault((int(s["lat"] // CELL), int(s["lon"] // CELL)), []).append(s)
    return grid


def stations_along(coords):
    """Stations within CORRIDOR_MILES of the route, each tagged with its mile along the route."""
    grid, found, mile = station_grid(), {}, 0.0
    for i, (lat, lon) in enumerate(coords):
        if i:
            mile += miles_between(*coords[i - 1], lat, lon)
        cell = (int(lat // CELL), int(lon // CELL))
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for s in grid.get((cell[0] + dx, cell[1] + dy), []):
                    if s["id"] not in found and miles_between(lat, lon, s["lat"], s["lon"]) <= CORRIDOR_MILES:
                        found[s["id"]] = {**s, "mile": round(mile, 1)}
    return list(found.values()), mile


def build_plan(start_text, finish_text):
    start, finish = geocode(start_text), geocode(finish_text)
    _, coords = get_route(start, finish)
    stations, total_miles = stations_along(coords)
    stops = plan_stops(stations, total_miles, settings.TANK_RANGE_MILES, settings.MPG)
    step = max(1, len(coords) // 1000)  # the map doesn't need every point
    return {
        "start": start_text,
        "finish": finish_text,
        "distance_miles": round(total_miles, 1),
        "total_fuel_cost": round(sum(s["cost"] for s in stops), 2),
        "fuel_stops": stops,
        "route": [[lat, lon] for lat, lon in coords[::step]],
    }


def route_api(request):
    """GET /api/route/?start=Chicago, IL&finish=Denver, CO"""
    start, finish = request.GET.get("start"), request.GET.get("finish")
    if not start or not finish:
        return JsonResponse({"error": "start and finish are required"}, status=400)
    try:
        plan = build_plan(start, finish)
    except ValueError as e:
        return JsonResponse({"error": str(e)}, status=400)
    except requests.RequestException as e:
        return JsonResponse({"error": f"map service failed: {e}"}, status=502)
    plan["map_url"] = request.build_absolute_uri("/map/?" + urlencode({"start": start, "finish": finish}))
    return JsonResponse(plan)


def route_map(request):
    """Same plan drawn on a map. Uses the cache, so no extra API calls."""
    return render(request, "map.html", {"plan": build_plan(request.GET["start"], request.GET["finish"])})
