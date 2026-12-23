# GTFS Bucaramanga (Metrolínea / SITME)

GTFS feed for Metrolínea / SITME, the mass transit system of Bucaramanga, Floridablanca and Piedecuesta in Santander, Colombia.

**Download:** https://github.com/ColombiaTransit/Gtfs-Bucaramanga/releases/latest/download/gtfs-bucaramanga.zip

This feed is unofficial. Lines and stops come from the route data of SITME. The passing times are estimates, and the hours come from sources of different dates. The [release notes](https://github.com/ColombiaTransit/Gtfs-Bucaramanga/releases/latest) list all assumptions.

| Route | Name |
|---|---|
| P1 | Cumbre - Quebradaseca |
| P2 | Cumbre - UIS |
| P3 | Bucarica - UIS |
| P8 | Tejaditos - UIS |
| P10 | El Carmen - UIS |
| P14 | Altamira - UIS |
| P16N | Nueva Colombia - UIS |
| P16S | Zafiro - UIS |
| P18 | Provenza Oriental - Terrazas |
| P19 | Café Madrid - Palomitas |
| RD27-15 | Portal del Valle - UIS |
| AN3 | Bosconia - Portal Norte |

The other city buses are in [gtfs-bucaramanga-urbana](https://github.com/ColombiaTransit/gtfs-bucaramanga-urbana).

## Building and releasing

```sh
pip install 'holidays>=0.60,<1'
python scripts/build_gtfs.py
```

This writes `build/gtfs-bucaramanga.zip` from the tables in `data/`. The calendar covers three months from the build date; use `--start` for another date. [PROVENANCE.md](data/PROVENANCE.md) describes every table and how it was made.

*Build and validate GTFS* does the same with tests and the MobilityData validator. *Release GTFS* publishes the feed when the data or scripts change on `main`, and every month to extend the calendar. The download address stays the same.

*Scrape SITME route data* saves the route data of SITME every Monday as an artifact. It does not change the feed.

## Research

- [Research register](research/research-register.md), written in November 2026. Files that it names and that are gone are in the [history](https://github.com/ColombiaTransit/Gtfs-Bucaramanga/tree/08cf08b) of this repository.
- [First and last departures by source](research/first_last_departure_evidence.csv)

## Next steps

- Add RG27 (Girón - UIS) when its hours and line are published.
- Find the current hours per day type and the peak hours.
- Check which street RD27-15 follows to the UIS: Carrera 33 or Carrera 27.
