import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import merge_feeds as m


def feed(agency, route, stops, start="20261223"):
    trip = f"{route}-weekday"
    return {
        "feed_info": [dict(feed_start_date=start, feed_contact_url="x")],
        "agency": [dict(agency_id=agency)],
        "routes": [dict(route_id=route, agency_id=agency)],
        "stops": [dict(stop_id=s, stop_name=s.removeprefix("sitme-")) for s in stops],
        "trips": [dict(trip_id=trip, route_id=route, service_id="weekday", shape_id=route)],
        "calendar": [dict(service_id="weekday", start_date=start)],
        "calendar_dates": [dict(service_id="weekday", date="20261225", exception_type="2")],
        "attributions": [dict(attribution_id="sitme")],
        "stop_times": [dict(trip_id=trip, stop_sequence=str(i), stop_id=s) for i, s in enumerate(stops, 1)],
        "shapes": [dict(shape_id=route, shape_pt_sequence="1")],
        "frequencies": [dict(trip_id=trip, start_time="05:00:00")]}


class MergeTests(unittest.TestCase):
    def setUp(self):
        self.sitme, self.urban = feed("metrolinea", "P1", ["10", "11"]), feed("unitransa", "1", ["e-a", "sitme-11"])

    def test_shared_stop_becomes_one(self):
        t = m.merge(self.sitme, self.urban)
        self.assertEqual([s["stop_id"] for s in t["stops"]], ["10", "11", "e-a"])
        self.assertEqual({r["trip_id"] for r in t["stop_times"] if r["stop_id"] == "11"}, {"P1-weekday", "1-weekday"})
        self.assertEqual((len(t["calendar"]), len(t["calendar_dates"]), len(t["agency"])), (1, 1, 2))

    def test_differences_are_refused(self):
        other = copy.deepcopy(self.urban)
        other["stops"][1]["stop_name"] = "Another place"
        with self.assertRaises(ValueError):
            m.merge(copy.deepcopy(self.sitme), other)
        with self.assertRaises(ValueError):
            m.merge(self.sitme, feed("unitransa", "1", ["e-a", "sitme-11"], start="20270101"))


if __name__ == "__main__":
    unittest.main()
