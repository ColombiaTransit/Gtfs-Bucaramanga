import math
import sys
import unittest
from collections import defaultdict
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import build_gtfs as b


def dist(a, c):
    return math.hypot((a[0] - c[0]) * 110600, (a[1] - c[1]) * 110480)


FAR = {"P1": "Quebradaseca", "P18": "Terrazas", "P19": "Palomitas", "AN3": "Portal Norte"}


class FeedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = b.build(date(2026, 12, 23))
        cls.stops = {s["stop_id"]: (float(s["stop_lat"]), float(s["stop_lon"])) for s in cls.t["stops"]}
        cls.names = {s["stop_id"]: s["stop_name"] for s in cls.t["stops"]}
        cls.lines, cls.patterns, cls.rows = defaultdict(list), defaultdict(list), defaultdict(list)
        for p in cls.t["shapes"]:
            cls.lines[p["shape_id"]].append((float(p["shape_dist_traveled"]), float(p["shape_pt_lat"]), float(p["shape_pt_lon"])))
        for r in b.read("patterns"):
            cls.patterns[r["pattern_id"]].append((r["stop_id"], float(r["shape_dist_traveled"])))
            cls.rows[r["pattern_id"]].append(r)

    def test_routes(self):
        self.assertEqual({r["route_short_name"] for r in self.t["routes"]},
                         {"P1", "P2", "P3", "P8", "P10", "P14", "P16N", "P16S", "P18", "P19", "RD27-15", "AN3"})
        self.assertEqual({s["stop_id"] for s in self.t["stop_times"]}, set(self.stops))
        self.assertGreater(len(self.stops), 480)

    def test_stops_lie_on_their_line(self):
        for pid, stops in self.patterns.items():
            line, away = self.lines[pid], []
            for sid, s in stops:
                i = max(1, next((i for i, p in enumerate(line) if p[0] >= s), len(line) - 1))
                p, q = line[i - 1], line[i]
                f = (s - p[0]) / ((q[0] - p[0]) or 1)
                away.append(dist((p[1] + f * (q[1] - p[1]), p[2] + f * (q[2] - p[2])), self.stops[sid]))
            self.assertLess(max(away), 90, pid)  # Large station areas such as Portal Norte
            self.assertLessEqual(sum(d > 45 for d in away), 2, pid)

    def test_distances_match_the_line(self):
        for pid, line in self.lines.items():
            for p, q in zip(line, line[1:]):
                self.assertLess(abs(dist(p[1:], q[1:]) - (q[0] - p[0])), 3, pid)
            self.assertEqual(self.patterns[pid][0][1], 0, pid)
            self.assertLess(abs(self.patterns[pid][-1][1] - line[-1][0]), 1, pid)
            for (_, x), (_, y) in zip(self.patterns[pid], self.patterns[pid][1:]):
                self.assertGreater(y, x, pid)
                self.assertLess(y - x, 2200, pid)

    def test_every_route_is_a_loop(self):
        for pid, stops in self.patterns.items():
            self.assertLess(dist(self.stops[stops[0][0]], self.stops[stops[-1][0]]), 250, pid)
            self.assertTrue(all(x[0] != y[0] for x, y in zip(stops, stops[1:])), pid)
            signs = list(dict.fromkeys(r["headsign"] for r in self.rows[pid]))
            self.assertEqual(len(signs), 2, pid)
            self.assertEqual(signs[0], FAR.get(pid, "UIS"), pid)
            if pid not in FAR:
                turn = next(r["stop_id"] for r in self.rows[pid] if r["headsign"] == signs[1])
                self.assertEqual(self.names[turn], "Transferencia Parque Estación UIS", pid)

    def test_public_names(self):
        for name in self.names.values():
            self.assertNotRegex(name, r"(?i)^$|^(inicio|fin|parada|paradero)\b|break|\b[ns]-[ns]\b|\s{2}|[.,]$")

    def test_speeds_are_plausible(self):
        for pid, rows in self.rows.items():
            speed = float(rows[-1]["shape_dist_traveled"]) / int(rows[-1]["run_seconds"]) * 3.6
            self.assertTrue(14 < speed < 19, (pid, speed))

    def test_frequencies_and_calendar(self):
        last = {}
        for f in self.t["frequencies"]:
            self.assertLess(f["start_time"], f["end_time"])
            self.assertGreaterEqual(f["start_time"], last.get(f["trip_id"], ""))
            last[f["trip_id"]] = f["end_time"]
        days = defaultdict(set)
        for trip in self.t["trips"]:
            days[trip["route_id"]].add(trip["service_id"])
        self.assertEqual({r for r, d in days.items() if len(d) < 3}, {"P18", "AN3"})
        added = {r["date"] for r in self.t["calendar_dates"] if r["exception_type"] == 1}
        self.assertEqual(added, {"20261225", "20270101", "20270111", "20270322"})


if __name__ == "__main__":
    unittest.main()
