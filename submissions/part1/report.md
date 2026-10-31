# QuikTrip — Part 1

## Repository and commit

Repository: [qah5030/QuikTrip](https://github.com/qah5030/QuikTrip).

Reconstructed Part 1 code commit: `2436a32aeda6f6c1b02a4cfbe5ebbc068f131aa8`, branch `part1-reconstructed`. This commit was created after Part 2 and is explicitly a reconstruction, not an original historical Part 1 checkpoint. It restores CSV-based search and a search-only Vue page while preserving main and its SQLite database. The branch has been pushed to GitHub: [exact reconstructed code commit](https://github.com/qah5030/QuikTrip/commit/2436a32aeda6f6c1b02a4cfbe5ebbc068f131aa8). Acceptance of this later reconstruction must be confirmed with the instructor. The combined main checkpoint remains bdff963d68996c474e0e9c31ffae47da2639551c.

## Implementation

QuikTrip separates Vue in frontend/ from Python FastAPI in backend/. Vue gathers a hotel-name query, sends a JSON API request, and presents matching stays in a plain table. FastAPI provides GET /api/hotels/search?q=...; Python performs trimmed, case-insensitive hotel-name search and joins trips to hotels through hotel_id. The interface includes explicit no-results feedback and useful source fields: hotel ID/name, city/state, nightly USD rate, trip ID/name, check-in, and check-out.

The supplied hotels.csv has 8 records with hotel_id, hotel_name, city, state, nightly_rate_usd. trips.csv has 12 records with trip_id, hotel_id, trip_name, check_in, check_out. Supplied text IDs and historical dates are preserved. The original Part 1 implementation read the CSVs directly. The reconstructed checkpoint reads the CSVs directly and has no SQLite or booking CRUD. Main separately retains SQLite and booking/history controls. No invented source records, real payments, authentication, or surge-pricing bonus is included.

## Verification

Evidence collected October 31, 2026. Existing source was inspected for Vue input/table responsibilities, controller routing, and backend hotel/trip joins. Earlier combined-app verification completed npm run build successfully (Vite 6.4.5, 10 modules) and all 10 model/search tests passed; reconstruction-specific results are recorded below. These automated checks are not browser evidence.

The following searches were executed against the earlier combined app through Vite's /api proxy using Python urllib. Expected and actual results matched:

| Action | Expected | Observed | Evidence type |
| --- | --- | --- | --- |
| Search Harbor Lantern Hotel | H001; T001 and T009 | HTTP 200; H001; T001 and T009 | Live API, not browser |
| Search Maple Square Inn | H002; T002 and T010 | HTTP 200; H002; T002 and T010 | Live API, not browser |
| Search NoSuchHotelXYZ | No matching hotels or stays | HTTP 200; empty hotels array | Live API, not browser |

User-captured browser evidence: the user supplied three Chrome screenshots of the reconstructed Part 1 app at http://127.0.0.1:5174/ on October 31, 2026 around 3:29 AM. The agent visually reviewed the attachments and copied them unchanged into docs/screenshots/. The agent did not personally operate the browser. The preview uses a temporary Vite configuration forwarding /api to the reconstructed backend on port 8001, so main's Part 2 services remain unchanged. No traveler selector or booking/history controls appear in these captures.

| Browser search | Expected | Observed in user-provided screenshot | Result |
| --- | --- | --- | --- |
| Harbor Lantern Hotel | H001; T001 and T009 | One matching hotel; H001, both trips, Boston MA, 150 USD nightly rate, and supplied dates visible | Matches expected |
| Maple Square Inn | H002; T002 and T010 | One matching hotel; H002, both trips, Boston MA, 120 USD nightly rate, and supplied dates visible | Matches expected |
| Hotel Tranzevania | No matching hotels/stays | Explicit “No hotels found” message naming Hotel Tranzevania; results table absent | Matches expected |

![User-captured reconstructed Part 1 Harbor Lantern Hotel results](https://github.com/qah5030/QuikTrip/blob/main/docs/screenshots/part1-reconstructed-harbor.png?raw=true)

![User-captured reconstructed Part 1 Maple Square Inn results](https://github.com/qah5030/QuikTrip/blob/main/docs/screenshots/part1-reconstructed-maple.png?raw=true)

![User-captured reconstructed Part 1 Hotel Tranzevania no-results message](https://github.com/qah5030/QuikTrip/blob/main/docs/screenshots/part1-reconstructed-no-results.png?raw=true)

The screenshot links target main's evidence folder, published with this submission report. The code under assessment is the separate reconstructed commit listed above. Screenshot files were checked byte-for-byte against originals. Earlier combined-app images remain separately preserved and are not used as evidence here. Browser no-match term Hotel Tranzevania differs from the separate API test NoSuchHotelXYZ.

## Project context and next steps

Project context for the published reconstructed code commit:

- [Setup/run README](https://github.com/qah5030/QuikTrip/blob/2436a32aeda6f6c1b02a4cfbe5ebbc068f131aa8/README.md)
- [Project rules: AGENTS.md](https://github.com/qah5030/QuikTrip/blob/2436a32aeda6f6c1b02a4cfbe5ebbc068f131aa8/AGENTS.md)
- [Design note](https://github.com/qah5030/QuikTrip/blob/2436a32aeda6f6c1b02a4cfbe5ebbc068f131aa8/docs/design.md)
- [Reconstruction prompt record](https://github.com/qah5030/QuikTrip/blob/2436a32aeda6f6c1b02a4cfbe5ebbc068f131aa8/prompts/part1-reconstruction.md)
- [Current handoff at that checkpoint](https://github.com/qah5030/QuikTrip/blob/2436a32aeda6f6c1b02a4cfbe5ebbc068f131aa8/handoffs/current.md)

The reconstructed branch passed four CSV-search tests and npm production build. Direct FastAPI ASGI requests confirmed Harbor Lantern Hotel → H001/T001/T009, Maple Square Inn → H002/T002/T010, and Hotel Tranzevania → no hotels (all HTTP 200). These do not establish browser behavior. The screenshots above now show the reconstructed search-only app on port 5174; they were supplied by the user and visually reviewed by the agent.

Remaining: verify instructor access; confirm acceptance of the later reconstruction with the instructor. No original historical checkpoint has been invented, and no Canvas submission has been performed. Root report.md remains the Part 2 report.
