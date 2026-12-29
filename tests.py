from unittest import TestCase

from optimizer import plan_stops


def station(id, mile, price):
    return {"id": id, "mile": mile, "price": price}


class PlanStopsTests(TestCase):
    def test_short_trip_needs_no_fuel(self):
        self.assertEqual(plan_stops([station(1, 100, 3.0)], total_miles=400), [])

    def test_buys_only_enough_to_finish(self):
        # 700 miles: arrive at mile 400 with 100 left, need 300, so buy 200 miles = 20 gal
        stops = plan_stops([station(1, 400, 3.0)], total_miles=700)
        self.assertEqual(stops[0]["gallons"], 20)
        self.assertEqual(stops[0]["cost"], 60)

    def test_tops_up_to_reach_a_cheaper_station(self):
        stops = plan_stops([station(1, 300, 4.0), station(2, 700, 2.0)], total_miles=1100)
        self.assertEqual([(s["id"], s["gallons"]) for s in stops], [(1, 20), (2, 40)])

    def test_fills_up_when_nothing_cheaper_ahead(self):
        stops = plan_stops([station(1, 400, 2.0), station(2, 800, 5.0)], total_miles=1300)
        self.assertEqual([(s["id"], s["gallons"]) for s in stops], [(1, 40), (2, 40)])

    def test_gap_too_long_is_an_error(self):
        with self.assertRaises(ValueError):
            plan_stops([station(1, 100, 3.0), station(2, 700, 3.0)], total_miles=1000)
