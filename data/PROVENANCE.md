# Where the data comes from

Made on 23 December 2026 from:

- **Public route data of SITME** (`apisitme.metrolinea.gov.co`), read on 21 December 2026 by the workflow *Scrape SITME route data*. A compact copy is in [research](../research/sitme-routes-2026-12-21.json.xz). It differs from the copy of 8 November 2026 in two points of route P1.
- **Management report of Metrolínea, second quarter of 2026:** routes in service, headways and number of buses.
- **Notices and posters** with the hours. The [table of departures](../research/first_last_departure_evidence.csv) names the source per route.

| File | Contents |
|---|---|
| `routes.csv` | Routes. The colours were chosen for this feed |
| `stops.csv` | Stops, with the location number of SITME as `stop_id` |
| `patterns.csv` | Stop order, with the distance along the line in metres, the run time in seconds and the headsign |
| `shapes.csv` | Route lines |
| `service.csv` | Service hours and headway per day type |

## How it was made

- **Lines:** the points of each route in the order of SITME. The centre of a stop area is only part of the line when it is close to it. In a check against the streets of OpenStreetMap, 99.9 per cent of the lines was within 15 metres of a street. P16S goes about 100 metres against a one-way street in OpenStreetMap, on Calle 2 in Piedecuesta. That was left as it is.
- **Stops:** the centre of the area of each stop. The same stop with two numbers became one stop, following the [decisions of November](../research/stop_identity_decisions_2026-11-09.csv). Repeated visits at the turning point became one visit.
- **Left out:** the visit of P2 to *Parque Turbay* on the way to the UIS, because the stop is about 400 metres from the line there. Also one repeated visit of P14 to *Calle 205 con Carrera 38A*.
- **Names:** from SITME, with the same style for all, accents corrected and the marks *S-n* and *N-s* for the direction removed.
- **Headsigns:** the far end, and from there the first stop area.
- **Travel time:** the SITME data has whole minutes between stops, with errors on some routes. The sums for P16S and RD27 give 18.4 and 18.8 km/h. For P1, P2, P3 and P19 they give 12.5 to 16.5 km/h. The feed uses 18.5 km/h for the routes to Piedecuesta and 15 km/h for the others. For P10, P14, P16N and P16S a loop then takes a little longer than the reported buses and headway allow.
