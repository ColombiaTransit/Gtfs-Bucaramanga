"""Check the built feed and print the release notes in Markdown."""
import csv
import io
import json
import sys
import zipfile
from pathlib import Path


def main(directory):
    notices = json.loads((directory / "validation/report.json").read_text())["notices"]
    count = lambda level: sum(n.get("totalNotices", 0) for n in notices if n.get("severity") == level)
    if count("ERROR"):
        raise SystemExit("Validator errors; refusing release")
    with zipfile.ZipFile(directory / "gtfs-bucaramanga.zip") as z:
        rows = lambda name: list(csv.DictReader(io.StringIO(z.read(name + ".txt").decode())))
        routes, stops, info, bands = rows("routes"), rows("stops"), rows("feed_info")[0], rows("frequencies")
    with zipfile.ZipFile(directory / "gtfs-bucaramanga-metropolitana.zip") as z:
        size = lambda name: len(list(csv.DictReader(io.StringIO(z.read(name + ".txt").decode()))))
        all_routes, all_stops = size("routes"), size("stops")
    area = json.loads((directory / "validation-metropolitana/report.json").read_text())["notices"]
    if any(n.get("severity") == "ERROR" for n in area):
        raise SystemExit("Validator errors in the combined feed; refusing release")
    area_warnings = sum(n.get("totalNotices", 0) for n in area if n.get("severity") == "WARNING")
    day = lambda d: f"{d[:4]}-{d[4:6]}-{d[6:]}"

    def hours(rid, service):
        b = [f for f in bands if f["trip_id"] == f"{rid}-{service}"]
        return f"{min(f['start_time'] for f in b)[:5]}-{max(f['end_time'] for f in b)[:5]}" if b else "none"

    def headway(rid):
        h = sorted({int(f["headway_secs"]) // 60 for f in bands if f["trip_id"].startswith(rid + "-")})
        return " / ".join(map(str, h))

    table = "\n".join(f"| {r['route_short_name']} | {r['route_long_name']} | {headway(r['route_id'])} | " +
                      " | ".join(hours(r["route_id"], s) for s in ("weekday", "saturday", "sunday")) + " |" for r in routes)
    print(f"""GTFS feed for Metrolínea / SITME, the mass transit system of Bucaramanga, Floridablanca and Piedecuesta. Unofficial: made by ColombiaTransit, not by Metrolínea.

**Lines and stops are the official ones. The passing times are estimates, and the hours come from sources of different dates.**

**Download one of the two:**

- [gtfs-bucaramanga.zip](https://github.com/ColombiaTransit/Gtfs-Bucaramanga/releases/latest/download/gtfs-bucaramanga.zip): Metrolínea / SITME only.
- [gtfs-bucaramanga-metropolitana.zip](https://github.com/ColombiaTransit/Gtfs-Bucaramanga/releases/latest/download/gtfs-bucaramanga-metropolitana.zip): Metrolínea / SITME and the [city buses](https://github.com/ColombiaTransit/Gtfs-bucaramanga-urbana) in one feed, with {all_routes} routes and {all_stops} stops. Where both use the same stop, it is in the feed once. Do not load it together with the separate feeds, because all trips would then be there twice. The [notes of the city bus feed](https://github.com/ColombiaTransit/Gtfs-bucaramanga-urbana/releases/latest) list the assumptions for those routes. MobilityData validator: errors 0, warnings {area_warnings}.

The rest of these notes is about Metrolínea / SITME.

The hours are the first and last departure from the first stop. With two headways, the short one is for the peak.

| Route | Name | Every (min) | Weekday | Saturday | Sunday, holiday |
|---|---|---|---|---|---|
{table}

Every route is one loop: out to the far end and back.

Valid from {day(info['feed_start_date'])} to {day(info['feed_end_date'])}. {len(routes)} routes, {len(stops)} stops. MobilityData validator: errors 0, warnings {count('WARNING')}.

## From published sources

- **Lines and stops:** the public route data of SITME, read on 21 December 2026.
- **Routes in service and headways:** the [management report of Metrolínea](https://metrolinea.gov.co/v3.0/sites/default/files/informe_de_gestion_2_trim_2026_con_anexos.pdf) for April to June 2026.
- **P19:** hours per day type and headways from the [municipality](https://www.bucaramanga.gov.co/noticias/ruta-complementaria-p19-incorpora-nuevos-medios-de-pago-y-fortalece/), valid from 1 September 2026.
- **P16N and P16S:** hours and headway published in July 2025, for all days.
- **AN3:** hours from a SITME poster, valid from 4 March 2026.
- **P18:** hours from a SITME poster without a date.
- **P1, P2, P3, P8, P10 and P14:** hours from the [poster of September 2024](https://www.metrolinea.gov.co/v3.0/sites/default/files/2024/9/09/archivos_articulo/rutas_pdf.docx.pdf). It has no separate hours per day.
- **RD27-15:** hours from Moovit, without a date.

## Assumptions

- **Peak:** 06:00-08:00 and 16:00-18:00 on weekdays. No source gives the current peak hours.
- **Weekends:** the off-peak headway all day.
- **P1, P2, P3, P8, P10 and P14 on weekends:** last departure at 21:00 at the latest on Saturday. On Sundays and public holidays from 05:30 to 20:00 at most. These limits are those of route PTB, which ran in April and May 2026.
- **AN3 has no service on Sundays, and P18 none at weekends:** only Moovit gives the days for these routes.
- **Passing times:** 18.5 km/h on the routes to Piedecuesta (P8, P16N, P16S, RD27-15) and 15 km/h on the others. This fits the run times in the SITME data and the number of buses in the management report.

## Known limits

- **RD27-15** follows Carreras 33 and 32 to the UIS in the SITME data. Older descriptions, and the short text in the same data, say Carrera 27. The feed follows the drawn line.
- **P16N and P16S:** there are plans to join them as P16. SITME still has two routes.
- **Stops** are at the centre of the area that SITME uses to detect a bus. The real stop can be some metres away.

**Not included in gtfs-bucaramanga.zip:**

- **RG27** (Girón - UIS). The start was announced for 17 December 2026, but no hours or street list were found.
- **PTB and PTN**, which ended on 31 May 2026.
- **The integrated city bus routes**, such as 3, 14 and 15. These are in the combined feed.
- **Fares.**

Corrections are welcome as an [issue](https://github.com/ColombiaTransit/Gtfs-Bucaramanga/issues), in Spanish or English. [PROVENANCE.md](https://github.com/ColombiaTransit/Gtfs-Bucaramanga/blob/main/data/PROVENANCE.md) describes how the data was made.

> **En español:** feed no oficial. Los recorridos y paraderos son los oficiales del SITME. Las horas de paso son aproximadas. Los horarios vienen de fuentes de distintas fechas; el servicio de sábados, domingos y festivos es en parte una suposición. La ruta RG27 de Girón todavía no está incluida.""")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
