"""Merge the SITME feed and the city bus feed into one feed for the whole metropolitan area.

Both feeds must be built for the same start date. The city bus feed copies stops of SITME with the prefix "sitme-".
Without that prefix they are the same stop, so all routes of both feeds share it.
"""
import argparse
import csv
import io
import json
import zipfile
from collections import defaultdict
from pathlib import Path

PREFIX = "sitme-"
KEYS = {"agency": ("agency_id",), "routes": ("route_id",), "stops": ("stop_id",), "trips": ("trip_id",),
        "calendar": ("service_id",), "calendar_dates": ("service_id", "date"), "attributions": ("attribution_id",),
        "stop_times": ("trip_id", "stop_sequence"), "shapes": ("shape_id", "shape_pt_sequence"),
        "frequencies": ("trip_id", "start_time")}
CONTACT = "https://github.com/ColombiaTransit/Gtfs-Bucaramanga/issues"


def load(path):
    with zipfile.ZipFile(path) as z:
        return {n.removesuffix(".txt"): list(csv.DictReader(io.StringIO(z.read(n).decode("utf-8-sig")))) for n in z.namelist()}


def merge(sitme, urban):
    if set(sitme) != set(urban):
        raise ValueError(f"The feeds have different files: {set(sitme) ^ set(urban)}")
    if sitme["feed_info"][0]["feed_start_date"] != urban["feed_info"][0]["feed_start_date"]:
        raise ValueError("The feeds have different start dates")
    known = {s["stop_id"] for s in sitme["stops"]}
    for row in urban["stops"] + urban["stop_times"]:
        sid = row["stop_id"].removeprefix(PREFIX)
        if sid in known:
            row["stop_id"] = sid
    out = {"feed_info": [{**sitme["feed_info"][0], "feed_contact_url": CONTACT}]}
    for name, key in KEYS.items():
        rows = {}
        for row in sitme[name] + urban[name]:
            k = tuple(row[c] for c in key)
            old = rows.setdefault(k, row)
            # The same ID may only come twice when it is the same thing.
            if any(old[c] != row[c] for c in old.keys() & row.keys() if name != "attributions"):
                raise ValueError(f"Conflict in {name}: {k}")
        out[name] = list(rows.values())
    check(out)
    return out


def check(t):
    ids = {n: {r[KEYS[n][0]] for r in t[n]} for n in ("agency", "routes", "stops", "trips", "calendar", "shapes")}
    links = [("routes", "agency_id", "agency"), ("trips", "route_id", "routes"), ("trips", "service_id", "calendar"),
             ("trips", "shape_id", "shapes"), ("stop_times", "trip_id", "trips"), ("stop_times", "stop_id", "stops"),
             ("frequencies", "trip_id", "trips")]
    for name, column, target in links:
        missing = {r[column] for r in t[name]} - ids[target]
        if missing:
            raise ValueError(f"{name}.{column} not in {target}: {sorted(missing)[:5]}")
    unused = ids["stops"] - {r["stop_id"] for r in t["stop_times"]}
    if unused:
        raise ValueError(f"Stops without service: {sorted(unused)[:5]}")


def write(tables, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, rows in sorted(tables.items()):
            f = io.StringIO(newline="")
            writer = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for r in rows for k in r)), restval="", lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
            z.writestr(f"{name}.txt", f.getvalue())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sitme", type=Path)
    parser.add_argument("urban", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    sitme, urban = load(args.sitme), load(args.urban)
    shared = {s["stop_id"].removeprefix(PREFIX) for s in urban["stops"]} & {s["stop_id"] for s in sitme["stops"]}
    if len(shared) < 300:
        raise SystemExit(f"Only {len(shared)} shared stops; expected more than 300")
    tables = merge(sitme, urban)
    write(tables, args.output)
    print(json.dumps({"shared_stops": len(shared), **{k: len(v) for k, v in tables.items()}}))


if __name__ == "__main__":
    main()
