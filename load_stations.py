"""One-time step: give each truck stop in the CSV a latitude/longitude.

The CSV only has city + state, so each city is looked up in the US Census
Gazetteer, a free file with the centre point of every US town:
https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2024_Gazetteer/2024_Gaz_place_national.zip

    python load_stations.py 2024_Gaz_place_national.txt

Reads fuel-prices.csv, writes stations.json (which the API loads).
"""

import csv
import json
import re
import sys


def clean(name):
    """'St. Louis city' -> 'stlouis', so CSV and Census names match."""
    name = re.sub(r" (city|town|village|CDP|borough)$", "", name.split(" (")[0])
    return re.sub(r"[^a-z]", "", name.lower().replace("saint", "st"))


towns = {}
with open(sys.argv[1]) as f:
    for row in csv.DictReader(f, delimiter="\t"):
        row = {k.strip(): v.strip() for k, v in row.items()}
        towns.setdefault((clean(row["NAME"]), row["USPS"]), (float(row["INTPTLAT"]), float(row["INTPTLONG"])))

stations = {}
with open("fuel-prices.csv") as f:
    for row in csv.DictReader(f):
        point = towns.get((clean(row["City"]), row["State"].strip()))
        if not point:
            continue  # not a US town we can place (includes Canadian rows)
        sid, price = row["OPIS Truckstop ID"], float(row["Retail Price"])
        if sid in stations and stations[sid]["price"] <= price:
            continue  # the CSV repeats some stops; keep the cheapest price
        stations[sid] = {
            "id": sid,
            "name": row["Truckstop Name"].strip(),
            "city": row["City"].strip(),
            "state": row["State"].strip(),
            "price": round(price, 3),
            "lat": point[0],
            "lon": point[1],
        }

with open("stations.json", "w") as f:
    json.dump(list(stations.values()), f)
print(f"Saved {len(stations)} stations")
