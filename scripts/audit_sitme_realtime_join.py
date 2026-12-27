"""Offline-only audit of public SITME route metadata against released GTFS."""
import argparse
import csv
import hashlib
import io
import json
from collections import Counter, defaultdict
from pathlib import Path
from zipfile import ZipFile

RETIRED = {"3302", "3317", "3343"}


def read_table(zip_file, name):
    return list(csv.DictReader(io.StringIO(zip_file.read(name + ".txt").decode("utf-8-sig"))))


def aliases_from(path):
    with open(path, encoding="utf-8", newline="") as stream:
        return {r["source_location_id"]: r["canonical_stop_id"] for r in csv.DictReader(stream)
                if r["identity_decision"] == "same_physical_stop"}


def lcs(left, right):
    """Length of longest common subsequence; preserves repeat occurrences."""
    row = [0] * (len(right) + 1)
    for a in left:
        prev = 0
        for j, b in enumerate(right, 1):
            old = row[j]
            row[j] = prev + 1 if a == b else max(row[j], row[j-1])
            prev = old
    return row[-1]


def route_code(code):
    return "P8" if code == "P08" else code


def audit(detail, stations, metro, combined, tpc, alias_path):
    payload = json.loads(detail.read_text(encoding="utf-8"))
    if payload.get("success") is not True:
        raise ValueError("SITME request not successful")
    source = payload["data"]
    station_rows = json.loads(stations.read_text(encoding="utf-8"))
    alias = aliases_from(alias_path)
    feeds = {}
    for kind, path in (("metro", metro), ("combined", combined), ("tpc", tpc)):
        with ZipFile(path) as z:
            routes = read_table(z, "routes")
            stops = read_table(z, "stops")
            trips = read_table(z, "trips")
            frequencies = read_table(z, "frequencies")
            stop_times = read_table(z, "stop_times")
        sequences = defaultdict(list)
        for row in stop_times:
            sequences[row["trip_id"]].append((int(row["stop_sequence"]), row["stop_id"]))
        feeds[kind] = {
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "route_ids": {r["route_id"] for r in routes},
            "stop_ids": {r["stop_id"] for r in stops},
            "trip_rows": trips,
            "seq": {k: [s for _, s in sorted(v)] for k, v in sequences.items()},
            "summary": {"routes": len(routes), "stops": len(stops), "trips": len(trips),
                        "stop_times": len(stop_times), "frequencies": len(frequencies),
                        "exact_times": dict(Counter(r.get("exact_times", "") for r in frequencies))}
        }
    active = [r for r in source if str(r["ROUTE"]["ID"]) not in RETIRED]
    counts = Counter(str(r["ROUTE"]["ID"]) for r in source)
    if any(n != 1 for n in counts.values()):
        raise ValueError("Duplicate SITME route ID")
    output = []
    for r in source:
        rid = str(r["ROUTE"]["ID"])
        code = route_code(r["ROUTE"]["CODE"])
        is_active = rid not in RETIRED
        seq = [str(x["LOCATION_ID"]) for x in sorted(r["STATIONS"], key=lambda x: int(x["ORDER"]))]
        canonical = [alias.get(s, s) for s in seq]
        gtfs = feeds["metro"]
        trip_patterns = {tuple(gtfs["seq"][t["trip_id"]]) for t in gtfs["trip_rows"]
                         if t["route_id"] == code}
        gtfs_seq = sorted(trip_patterns)
        output.append({
            "source_route_id": rid, "source_code": r["ROUTE"]["CODE"],
            "company_id": str(r["COMPANY_ID"]), "gtfs_route_id": code if is_active and code in gtfs["route_ids"] else None,
            "scope": "active_static" if is_active else "retired_exclude",
            "detail_rows": len(r["DETAIL"]), "station_occurrences": len(seq),
            "schedule_rows": len(r["ROUTE_SCHEDULLE"]), "novelty_rows": len(r["ROUTE_SCHEDULLE_NOVELTY"]),
            "dispatch_rows": len(r["ROUTE_DISPATCHS"]),
            "exact_stop_occurrences_in_metro": sum(s in gtfs["stop_ids"] for s in seq),
            "canonical_stop_occurrences_in_metro": sum(s in gtfs["stop_ids"] for s in canonical),
            "canonical_stop_occurrences_in_combined": sum(s in feeds["combined"]["stop_ids"] for s in canonical),
            "canonical_stop_occurrences_in_tpc": sum(s in feeds["tpc"]["stop_ids"] for s in canonical),
            "distinct_trip_patterns": len(gtfs_seq) if is_active else 0,
            "pattern_matches": [
                {"gtfs_stop_count": len(p), "lcs": lcs(canonical, p),
                 "gtfs_missing_from_source": sorted(set(p) - set(canonical))}
                for p in gtfs_seq] if is_active else [],
            "source_location_ids_not_in_metro": sorted(set(canonical) - gtfs["stop_ids"]),
        })
    active_rows = [r for r in output if r["scope"] == "active_static"]
    active_ids = {str(r["ROUTE"]["ID"]) for r in active}
    return {
        "source_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (detail, stations)},
        "feeds": {k: {"sha256": v["sha256"], **v["summary"]} for k, v in feeds.items()},
        "source_route_records": len(source), "source_distinct_codes": len({r["ROUTE"]["CODE"] for r in source}),
        "separate_station_rows": len(station_rows),
        "separate_station_rows_active": sum(str(r["ROUTE_ID"]) in active_ids for r in station_rows),
        "active_detail_rows": sum(r["detail_rows"] for r in active_rows),
        "active_station_occurrences": sum(r["station_occurrences"] for r in active_rows),
        "active_exact_occurrences_in_metro": sum(r["exact_stop_occurrences_in_metro"] for r in active_rows),
        "active_canonical_occurrences_in_metro": sum(r["canonical_stop_occurrences_in_metro"] for r in active_rows),
        "active_canonical_occurrences_in_combined": sum(r["canonical_stop_occurrences_in_combined"] for r in active_rows),
        "active_canonical_occurrences_in_tpc": sum(r["canonical_stop_occurrences_in_tpc"] for r in active_rows),
        "active_gtfs_route_matches": sum(r["gtfs_route_id"] is not None for r in active_rows),
        "active_source_routes_in_combined": sum(r["gtfs_route_id"] in feeds["combined"]["route_ids"] for r in active_rows),
        "tpc_route_ids_overlapping_metro": sorted(feeds["metro"]["route_ids"] & feeds["tpc"]["route_ids"]),
        "metro_stop_ids_missing_from_combined": sorted(feeds["metro"]["stop_ids"] - feeds["combined"]["stop_ids"]),
        "metro_stop_ids_shared_with_tpc": len(feeds["metro"]["stop_ids"] & feeds["tpc"]["stop_ids"]),
        "routes": output,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("detail", "stations", "metro", "combined", "tpc", "aliases"):
        p.add_argument("--" + name, required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    a = p.parse_args()
    result = audit(a.detail, a.stations, a.metro, a.combined, a.tpc, a.aliases)
    a.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
