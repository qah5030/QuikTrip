# QuikTrip

QuikTrip is a classroom hotel-stay application. Part 1 searches the supplied hotels by name and displays their offered trips. Part 2 adds persistent simulated booking creation, history, cancellation, and deletion. Bonus work is excluded.

## Structure and data

- `backend/`: Python FastAPI JSON controllers and SQLite models.
- `frontend/`: Vue page served by Vite.
- `backend/data/`: supplied CSVs and original instructor guide/diagrams, copied unchanged from `expedia-lite-data.zip`.
- `docs/starter/`: original demo API, Vue component, and README preserved for reference; not used by the active app.
- `report.md`: Part 2 implementation and verification report (Part 1 report preserved in docs/part1-report.md).

Keep `hotels.csv` and `trips.csv` in `backend/data/` with their original names and headers. The backend reads UTF-8 BOM files using `utf-8-sig`, preserving text IDs. All four CSVs seed SQLite once on first startup. No fabricated records are used.

## Setup and run

Use Python 3.10+ and Node.js 22 LTS with npm. Dependencies have not been installed by the agent. When ready, run from the project folder (recommended name: `QuikTrip`):

```sh
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

In a second terminal, from the project folder:

```sh
cd frontend
npm install
npm run dev
```

Open the URL printed by Vite, normally http://localhost:5173. Vite proxies `/api` to port 8000. API documentation: http://127.0.0.1:8000/docs. On Windows activate with `.venv\Scripts\activate`.

## Data and MVC design

SQLite is included with the selected Python interpreter; do not install `sqlite3` with pip. FastAPI startup creates `backend/data/quiktrip.sqlite3` by default. Set `QUIKTRIP_DB` to an absolute file path to use another database (its parent must exist). Keep this file across restarts. Deleting it creates a fresh seed database next startup and loses application changes.

The first initialization imports all four CSVs and writes a seed marker in the same transaction. Later startups do not import, overwrite, or restore seed rows, even if bookings have been deleted. IDs are text; new booking IDs use a B-prefixed UUID, with uniqueness enforced by SQLite. Foreign keys are enabled on every connection. There is no seed-count capacity limit. CSV edits after initialization do not update the database.

MVC mapping: `backend/app/models.py` owns SQL schema, relationships, seeding, and persistence; `backend/app/controllers.py` owns request validation and API routes; `frontend/src/App.vue` is the view. `backend/app/main.py` owns startup/error wiring. See `docs/design.md`.

## JSON API

- `GET /api/hotels/search?q=Harbor%20Lantern`: Part 1 contract preserved, now backed by SQLite. Returns matching hotel fields with joined `trips` arrays. Blank input is HTTP 400; no match is HTTP 200 with an empty array.
- `GET /api/users`: all demo travelers, without a seed-size limit.
- `GET /api/bookings?user_id=U006`: joined booking history; empty history is `[]`.
- `POST /api/bookings` with `{"user_id":"U006","trip_id":"T001"}`: creates a confirmed simulated booking, HTTP 201.
- `PATCH /api/bookings/{booking_id}` with `{"status":"cancelled"}`: retains the booking in history.
- `DELETE /api/bookings/{booking_id}`: removes the booking, HTTP 204.

Missing referenced users/trips/bookings return HTTP 404. Invalid request bodies return HTTP 422. Operational database failures return HTTP 503. New records are queried dynamically. The UI exposes CRUD for bookings, not for hotel/trip/user administration.

Search remains a trimmed, case-insensitive hotel-name substring, performed in Python/SQLite. Historical classroom dates remain usable. Duplicate bookings are allowed because no uniqueness rule or capacity is supplied. New booked-on dates use the backend's local calendar date. No real reservations, authentication, payments, or surge pricing are implemented.

The current workspace folder remains `Quik-Trip`: renaming its root requires parent-directory access and may affect the attached workspace. Rename it to `QuikTrip` when the workspace is closed or authorize a coordinated rename. Active app naming is QuikTrip; preserved instructor and starter materials retain their original text.

## Checks and manual verification

Without third-party dependencies:

```sh
cd backend
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

After frontend dependencies are installed, `cd frontend` then `npm run build` checks compilation. No frontend test/lint script is configured.

With both servers running, enter each term and click Search:

| Term | Expected hotel | Expected table trip IDs |
| --- | --- | --- |
| Harbor Lantern Hotel | H001 | T001, T009 |
| Maple Square Inn | H002 | T002, T010 |
| NoSuchHotelXYZ | None | No rows; explicit no-results message |

Capture browser screenshots for each case and add them to the report. Blank input should display “Enter a hotel name.” See `report.md` for checks actually performed and outstanding verification.

## Part 2 manual verification

After setup, start both servers. Choose **Demo Traveler 6 (U006)**, whose seed history is empty. Search **Harbor Lantern Hotel**, then click **Book demo stay** for T001. Record its new booking ID; verify it is confirmed in history. Refresh the browser, select U006 again, and verify the same booking remains.

Click **Cancel** on that booking: verify the same ID remains with status cancelled. Create a second booking and record its ID. Click **Delete** for the second booking and confirm deletion; verify it disappears while the cancelled booking stays. Capture screenshots of creating, cancelling, and deleting through the UI.

Stop both servers with Ctrl+C and restart using the same commands and database path. Refresh, reselect U006, and verify the cancelled booking remains and the deleted ID is absent. Verify seed users/hotels/trips are not duplicated. For a stronger seed-marker check, cancel B001 and delete B002 through U001's history (only if you want these persistent demo changes), restart again, and verify B001 remains cancelled and B002 stays absent. Do not delete the database between these checks. Automated tests perform these seed-mutation checks in temporary databases instead.

Verification actually performed is listed in report.md; browser/server checks above remain manual.

## Assignment 2 Part One: live discovery

The top section now accepts an exact five-digit U.S. ZIP string and displays a connected Leaflet map and hotel list. Classroom search, supplied data, and simulated booking history remain below.

Copy `backend/.env.example` to `backend/.env` and replace its placeholder with your Geoapify API key. Alternatively set `GEOAPIFY_API_KEY` in the backend environment. Never add the key to Vue, Vite variables, screenshots, or Git. No key is bundled. The existing `.gitignore` ignores `.env`. The lightweight backend reader supports a plain `GEOAPIFY_API_KEY=value` line; it is not a general dotenv parser.

Use the existing backend/frontend startup commands above. Leaflet 1.9.4 is installed and recorded in `frontend/package-lock.json`; fresh checkouts can run `npm ci`. No new Python packages are required.

`GET /api/discovery?zip=02108` returns provider, center, radius_m, limit, limit_reached, omitted_count, and hotels. Each external hotel has a provider place_id, name or honest fallback, optional address, latitude, longitude, and computed straight-line distance_m. These are separate from the original sample Hotel model; prices, ratings, room inventory, and reservations are not inferred.

FastAPI asks Geoapify for a U.S. postcode and accepts only an exact returned postcode, country_code=us, result_type=postcode, and valid point. It then requests accommodation.hotel within 5,000 meters, capped at 50 results. Invalid input is 400; unresolved ZIP is 404; provider failures are 502; missing configuration and provider rate limits are 503. Error bodies contain `detail.code` and `detail.message`. Missing identifiers/coordinates and out-of-radius places are omitted with a count; duplicate identifiers are collapsed. Provider coverage is not exhaustive.

Map tiles use OpenStreetMap without a browser API key. Attribution remains visible. Normal browser tile caching is retained; no bulk/offline download feature is implemented.

Repeatable fixture UI checks (not live data): stop the normal backend and run from the project root:

```sh
QUIKTRIP_DB=/tmp/quiktrip-fixture.sqlite3 backend/.venv/bin/python backend/tests/serve_discovery_fixture.py
```

Run the frontend normally. Fixture ZIPs: 02108 returns three explicitly labeled test records; 00000 is unresolved; 10001 is successfully empty; 99999 simulates a rate limit. Other syntactically valid ZIPs use the same synthetic point and must not be treated as real location evidence. The normal production entry point never imports the harness. Stop it with Ctrl+C and restart `app.main:app` for live search. Use one browser at a time with this single-worker manual fixture harness.

Assignment 2 report: `submissions/assignment2-part1/report.md`. Early mockup and fixed provider-shaped JSON: `docs/assignment2-part1/`. Live Geoapify and browser verification passed on December 2, 2026. The student provided an unlisted Kaltura demo and confirmed the phone-width layout. See the report for the assessed commit, video link, evidence scope, and startup certificate setting.

### macOS Python certificate configuration verified December 2

On this machine, Python 3.13's default OpenSSL certificate bundle was missing. The normal HTTPS request failed certificate validation. The existing macOS CA bundle succeeded without installing a dependency or disabling TLS verification. Start the backend from `backend/` with:

```sh
SSL_CERT_FILE=/etc/ssl/cert.pem .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

This setting is per-process, contains no secret, and preserves certificate verification. Other systems should use their own valid CA bundle or normal working Python defaults. Live ZIP 02108 was subsequently verified in the API and browser; see the updated Assignment 2 report.
