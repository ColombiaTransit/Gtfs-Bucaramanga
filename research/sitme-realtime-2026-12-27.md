# Bucaramanga — GTFS Realtime investigation (2026-12-27)

Status: **research complete for the accessible public evidence; no live feed approved for publication**.
Scope: Metrolínea/SITME (12 published routes), metropolitan TPC (45 published routes), combined static GTFS (57 routes).
No static feed, release, recurring job or production endpoint changed. All requests were bounded read-only public requests; no account or payment data accessed.

## 1. Passenger application and web evidence

- Official [municipal announcement](https://www.bucaramanga.gov.co/noticias/el-sitme-impulsa-la-transformacion-tecnologica-y-modernizacion-del-transporte-metropolitano/) describes SITME APP real-time information. [Unitransa](https://unitransa.com/noticias/app-para-pagar-pasajes-y-planificar-viajes-del-sitme/) and [Vanguardia](https://www.vanguardia.com/area-metropolitana/bucaramanga/2026/04/05/metrolinea-lanza-app-para-recargar-pasajes-y-consultar-rutas-en-bucaramanga/) describe GPS and predicted arrival information. Claims are not payload evidence, and coverage is not demonstrated for all routes.
- Android package [com.metgroupsas.siumetrolinea](https://play.google.com/store/apps/details?id=com.metgroupsas.siumetrolinea), MET GROUP S.A.S. A current APK binary was unavailable in the accessible project files; no fresh APK decompilation is claimed. Current public [passenger website](https://sitme.metrolinea.gov.co/) was independently inspected instead.
- Public bundles retrieved December 27: main-HGSIFOBK.js, chunk-P5R6UAH2.js (map/subscription/news), chunk-U3J2C3MC.js (route metadata), chunk-6LK4ZZ72.js (configuration). Observed config: SITME API https://apisitme.metrolinea.gov.co, client 195; VOA backend https://api.voa.metgroupsas.com.
- Socket.IO namespace `/monitoring-route-v2`, websocket transport, `subscribeToMonitoringContraint` (original spelling), event pattern `Route_monitoring_data_notify_<routeId>_<currentRoom>`, `vehicleTrackingEvent`. Route-list UI passes the client ID (195) as room while a suggested-route flow passes a company ID (99 in current route metadata); client customization also gates VOA usage via CLIENTS_VOA_ID. Neither room is asserted to be working; do not indiscriminately enumerate rooms.
- The client contains an Authorization query credential whose decoded expiry is 2025-11-29 15:59:09 UTC. It was not reused, copied or committed. It is not proof of authorized external redistribution. Earlier documented probes [42521353570](https://github.com/ColombiaTransit/Gtfs-Bucaramanga/actions/runs/42521353570) (PTB, now retired) and [42521884064](https://github.com/ColombiaTransit/Gtfs-Bucaramanga/actions/runs/42521884064) (P19) connected but received no monitoring payload in 40/120 seconds, using that historical credential. No new authenticated monitoring test performed. Current HTTP snapshot was around 02:53–02:57 COT, outside ordinary operating hours, so cannot prove absence of vehicles.

### Field candidates (client code, not verified event payload)

| Source field | Proposed interpretation | Requirement |
|---|---|---|
| TRACKING.LATITUDE / LONGITUDE | VehiclePosition.position | Real payload, coordinate range, shape-distance QA |
| TRACKING.DATE | VehiclePosition.timestamp | Parse time zone, prove freshness; never replace by retrieval time |
| TRACKING.COURSE / SPEED | bearing / speed | Confirm units and ranges; GTFS-RT speed is m/s |
| VEHICLE_INTERNAL_CODE | opaque stable vehicle identifier candidate | Verify scope, uniqueness and permission; do not expose plate or personal data |
| NEXT_LOCATION | next location candidate | May be a label, not a stop ID; repeated stops require source occurrence/order |
| THEORIC_TIME_AT_LOCATION / REAL_TIME_AT_LOCATION | theoretical and actual/predicted station times | Semantics, absolute timestamps, stop identity and trip instance unverified |
| Event route ID | GTFS route_id | Explicit mapping below, no guessed routes |

No valid VehiclePosition, TripUpdate payload or original GTFS-RT protobuf URL found. No feed catalog hit for an independently published operator GTFS-RT endpoint from targeted Mobility Database/Transitland and public web searches; absence not proven.

## 2. Live public HTTP checks

Date 2026-12-27, client 195, without credentials.

| URL (base https://apisitme.metrolinea.gov.co) | HTTP | Result |
|---|---:|---|
| /route/detail/195/2026-12-27 | 200 | 15 records, 14 distinct route codes; 10,295,157 bytes |
| /route/stations/195/2026-12-27 | 200 | 529 rows, 526 active-scope; 690,456 bytes |
| /report_failure_emergency/by_date/2026-12-27/195 | 200 | [] |
| /report_failure_emergency/by_date/2026-12-26/195 | 200 | [] |
| /news_category | 200 | 3 categories: news, tips, events |
| /news/category/1/195?page=1&search=&sortBy=createdAt%3ADESC | 200 | 3 news items total; latest dated November 30, subsidy rather than service disruption |

The alert endpoint is actually called by the guest web UI, but zero rows on two dates does not establish completeness. The news API did not return the December 4 official service notice; use the operator's press room too. No raw payloads or JS copies committed. Raw route response SHA256 and aggregate repeatable audit in [sitme-realtime-join-2026-12-27.json](sitme-realtime-join-2026-12-27.json).

All 15 routes had empty ROUTE_SCHEDULLE, ROUTE_SCHEDULLE_NOVELTY and ROUTE_DISPATCHS. DETAIL and STATIONS are static route geometry and checkpoints, not independent GPS observations or actual dispatches. Separate stations response is not a substitute for the per-route ordered STATIONS records.

## 3. Static join and route coverage

Compared the published Metrolínea and combined releases v2026.12.23-2, TPC v2026.12.23-1 (valid December 23, 2026–March 22, 2027). 33/168/135 trip templates respectively; 69/352/283 frequency rows, every exact_times=0. All SITME current route IDs map to both static outputs; P08 normalizes only to P8. PTB and two PTN source IDs are retired by existing project decision (May 31, 2026) and must not be reintroduced merely because API metadata remains.

| SITME ID | GTFS ID | Station visits | Canonical visits with GTFS ID | Ordered match / GTFS pattern length |
|---:|---|---:|---:|---:|
| 3351 | P1 | 58 | 57 | 56/57 |
| 3352 | P2 | 73 | 73 | 69/69 |
| 3353 | P3 | 65 | 65 | 64/64 |
| 3345 | P8 | 125 | 122 | 121/124 |
| 3354 | P10 | 128 | 127 | 120/121 |
| 3346 | P14 | 109 | 109 | 105/105 |
| 3342 | P16N | 89 | 76 | 76/89 |
| 3341 | P16S | 91 | 86 | 86/91 |
| 3355 | P18 | 35 | 35 | 30/30 |
| 3357 | P19 | 67 | 66 | 63/64 |
| 3350 | RD27 | 94 | 81 | 80/93 |
| 3356 | AN3 | 16 | 16 | 15/15 |
| 3302 | retired PTB | — | — | — |
| 3317, 3343 | retired PTN | — | — | — |

12 active routes, 10,699 DETAIL records, 950 source station occurrences. Exact ID hits 909/950; approved aliases yield 913/950 (96.1%) in both feeds. This is **global ID presence**, not equivalent to exact ordered route alignment. Longest common subsequence uses original source ORDER versus each GTFS stop_sequence, preserving repeated station visits. P16N, P16S, RD27 require additional identity review; no automatic spatial or name merge, no change to the curated static source. Distinct directional stops remain separate. Combined preserves all 502 Metrolínea stop IDs; TPC has zero overlapping stop IDs or route IDs, so SITME cannot be applied to 45 TPC routes.

Repeat offline:
```sh
python scripts/audit_sitme_realtime_join.py \
  --detail detail.json --stations stations.json \
  --metro metro.zip --combined combined.zip --tpc tpc.zip \
  --aliases research/stop_identity_decisions_2026-11-09.csv \
  --output research/sitme-realtime-join-2026-12-27.json
python -m unittest discover -s tests -p test_sitme_realtime_join.py
```

## 4. Alerts

Confirmed a usable official **human-readable** source. [December 4 press notice](https://www.metrolinea.gov.co/v3.0/comunicado-de-prensa-sitme-anuncia-ajuste-en-los-horarios-de-cierre-de-operacion-por-finalizacion) announces weekday closing times matching Saturday from December 7, no explicit end date. Last service reported: Portal Norte 21:30, Parque Estación UIS 20:50, Provenza Occidental 21:15, Portal Piedecuesta 21:40. This is a separate static schedule review item as well; do not alter all routes or assume a season end date. Confirm superseding notices and route-specific operating windows before updating travel data.

[November 12 detour notice](https://www.metrolinea.gov.co/v3.0/sitme-informa-sobre-desvios-operacionales-por-concierto-de-chayanne-en-bucaramanga-2303) provides a bounded historical example (13:00 Nov 12 to 01:00 Nov 13, America/Bogota). Four unambiguous SITME codes P8/P14/P16S/P16N can be mapped to GTFS; two integrated route codes 17 and 50 have different names from current TPC route IDs 17 and 50, therefore quarantine both pending operator/variant crosswalk. This is a retrospective DETOUR example, not active on Dec 27 and not a production feed. No route-specific cancellations inferred. Use publisher-approved notices with stable alert IDs, dates, source links, Spanish text, explicit selectors, and validity windows. No auto-publication before confirmation of rights and current status.

## 5. Separate TPC investigation

[AMB PIDM management report, pp. 14–17](https://www.amb.gov.co/download/34838/) documents TPC fleet-monitoring pilots since October 2020, access to operator-provided GPS systems, and independent choice of technology by each operator. The table for Unitransa/TuSatelital shows dispatch/checkpoint, map, historical and route deviation functionality, but no public passenger information module at the time. This is historical documentation, not a current full-provider matrix. [TuSatelital vendor site](https://tusatelital.co/tusatelitalweb/) names Unitransa as a customer; [Android app](https://play.google.com/store/apps/details?id=inkco.tusatelital.site) is a fleet-management tool, not an open passenger API. [2026 audit reporting](https://unitransa.com/noticias/auditoria-revela-fallas-en-controles-de-la-autoridad-de-transporte-quien-vigila-las-buseta-en-bucaramanga/) raises doubts about systematic oversight despite GPS requirements. No access to private fleet portals requested or attempted. Need an authorized AMB/operator integration and a route/stop/vehicle crosswalk; do not assign provider coverage citywide based on Unitransa.

## 6. GTFS-RT decision and acceptance gates

| Component | State | Next gate |
|---|---|---|
| VehiclePositions SITME | plausible, blocked | authorized/current integration, actual fresh event samples, position/shape checks, stable identifiers and route mapping |
| TripUpdates SITME | not established | real trip instances, source stop ID/order, ETA semantics with service date; no prediction invented from headway |
| ServiceAlerts SITME | public notices verified; API empty on tested dates | manually review/confirm current scope and expiry, permissions, validate GTFS selectors and protobuf |
| TPC VehiclePositions / TripUpdates | operational GPS exists; no public passenger feed verified | ask AMB and operators for official dataset/API and redistribution permission |
| TPC ServiceAlerts | limited official integrated notices | identity crosswalk, agency-specific authoritative notices |

[GTFS-RT frequency best practices](https://gtfs.org/documentation/realtime/realtime-best-practices/): frequency-based trips require actual trip_id/start_date/start_time, UNSCHEDULED relationship, absolute arrival/departure time instead of delay; do not collapse multiple vehicles into a single frequency trip template. Can consider route-level positions without fabricated trip IDs once actual route/vehicle/timestamp evidence is available. Require stable vehicle pseudonyms, deduplication, chronological timestamps, freshness target <=90 seconds for positions/updates and <=10 minutes for alerts, no stale observations refreshed with poll timestamp, documented source availability and license. No credentials in repository, no vehicle plates, no account/customer data. Use service-hours test (P8, RD27, P19 and one other route) with legitimate current access, then test on both feed releases. Publish no empty placeholder pretending service is live.

Verdict: **SITME is a strong future integration candidate, not an operational GTFS-RT feed today. ServiceAlerts have an independent credible source. TPC is separately promising but requires cooperation.**
