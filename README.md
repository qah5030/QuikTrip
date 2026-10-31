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
