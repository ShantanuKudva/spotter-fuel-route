def plan_stops(stations, total_miles, tank=500, mpg=10):
    """Pick the cheapest places to buy fuel along a route.

    stations: dicts with "mile" (position along the route) and "price".
    The truck starts with a full tank. At each stop:
      - if a cheaper station is within one tank, buy just enough to reach it
      - else if the finish is within one tank, buy just enough to finish
      - else fill up and go to the cheapest station within one tank
    """
    stations = sorted((s for s in stations if 0 < s["mile"] < total_miles), key=lambda s: s["mile"])
    here = {"mile": 0, "price": float("inf")}  # the start: nothing to buy here
    fuel = tank  # miles of range left in the tank
    stops = []

    while True:
        in_range = [s for s in stations if here["mile"] < s["mile"] <= here["mile"] + tank]
        cheaper = next((s for s in in_range if s["price"] < here["price"]), None)

        if cheaper:
            target, need = cheaper, cheaper["mile"] - here["mile"]
        elif total_miles - here["mile"] <= tank:
            target, need = None, total_miles - here["mile"]
        elif in_range:
            target, need = min(in_range, key=lambda s: s["price"]), tank
        else:
            raise ValueError(f"No fuel station within {tank} miles after mile {here['mile']:.0f}")

        buy = max(0, need - fuel)  # miles of range to buy here
        if buy:
            gallons = buy / mpg
            stops.append({**here, "gallons": round(gallons, 2), "cost": round(gallons * here["price"], 2)})
            fuel += buy

        if target is None:
            return stops
        fuel -= target["mile"] - here["mile"]
        here = target
