import csv
import tempfile
import unittest
from pathlib import Path
from scripts.audit_sitme_realtime_join import aliases_from, lcs, route_code


class SitmeJoinTest(unittest.TestCase):
    def test_route_code(self):
        self.assertEqual(route_code("P08"), "P8")
        self.assertEqual(route_code("P16N"), "P16N")
        self.assertEqual(route_code("PTN"), "PTN")

    def test_repeated_stops_are_occurrences(self):
        self.assertEqual(lcs(["a", "b", "a", "c"], ["a", "a", "c"]), 3)
        self.assertEqual(lcs(["a", "b"], ["b", "a"]), 1)
        self.assertEqual(lcs([], ["a"]), 0)

    def test_only_confirmed_physical_aliases(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "aliases.csv"
            p.write_text("source_location_id,canonical_stop_id,identity_decision\n"
                         "a,b,same_physical_stop\n"
                         "c,d,distinct_directional_stop\n"
                         "e,f,unknown\n", encoding="utf-8")
            self.assertEqual(aliases_from(p), {"a": "b"})


if __name__ == "__main__":
    unittest.main()
