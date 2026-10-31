# QuikTrip — Part 2 Report

## Repository and commit

Continued the existing reviewed Part 1 implementation in `/Users/queronhopejr/Documents/Organized Files/Classes/IST 402/Quik-Trip`. Inspected AGENTS.md, README, source/configuration, Part 1 tests/report, data-pack guide, and all four CSV headers and records before changing code. No separate full instructor rubric was present; the user's Part 2 requirements govern scope. The pack guide is supporting material, not independent authorization for unrelated work.

Git status/remotes report “not a git repository.” No repository URL or commit hash is available or fabricated. Nothing was initialized, committed, pushed, merged, or submitted. Physical root remains Quik-Trip; active app name is QuikTrip. Part 1 report is preserved at docs/part1-report.md.

## Implementation

Kept Vue frontend/ and Python FastAPI backend/ communicating through JSON. Part 1 hotel-name search remains available with the same response structure, now backed by SQLite rather than rereading CSVs for every search.

Models (`backend/app/models.py`) own schema, relationships, seed transaction, and persistent operations. Controllers (`backend/app/controllers.py`) validate requests and route CRUD to models. Vue (`frontend/src/App.vue`) provides search, traveler selection, booking creation, joined history, cancellation, deletion confirmation, API errors, and loading/empty states. Main application startup initializes the database. See docs/design.md for the MVC mapping.

Supplied schema: 8 hotels, 12 trips, 6 users, 6 bookings. trips.hotel_id references hotels.hotel_id; bookings.user_id references users.user_id; bookings.trip_id references trips.trip_id. All IDs remain text, with the original values preserved. Startup creates schema and seeds all four CSVs in one immediate transaction with a seed marker. Later startup never reloads seed records, including when original bookings have been deleted. Connections enable foreign keys and commit/close after operations. New bookings receive B-prefixed UUID IDs with a primary-key uniqueness constraint. No seed-size capacity restriction exists.

Cancellation updates status to cancelled and retains history; deletion removes the row. Only bookings have UI CRUD; hotels/trips/users are referenced dynamically, including records added after seeding. No capacity or duplicate-booking rule is provided, so multiple simulated bookings are permitted. Historical classroom dates remain usable. The UI does not add fake records, authentication, real reservations, payments, or surge pricing.

Changed existing files: `.gitignore`, `README.md`, `backend/app/main.py`, `backend/app/search.py`, `backend/tests/test_search.py`, `frontend/src/App.vue`, `frontend/src/style.css`, `report.md`.

Added: `backend/app/models.py`, `backend/app/controllers.py`, `backend/tests/test_models.py`, `docs/design.md`, `docs/part1-report.md`, `prompts/part2.md`, `handoffs/current.md`. No supplied CSV or instructor reference file was edited.

## Verification

Executed verification on October 31, 2026 in the existing renamed `QuikTrip` workspace. No SQLite file existed before startup, so FastAPI performed its first normal seed into `backend/data/quiktrip.sqlite3`. No existing database was removed or reset. No source fixes or dependency-version changes were needed. Git still reports “not a git repository”; no URL or commit hash is available.

### Installs and checks

Commands below ran from the indicated folder. Shell execution required tool-level permission for the renamed workspace; all listed commands completed successfully.

| Action / exact command | Observed result | Status |
| --- | --- | --- |
| backend: `python3 -m venv .venv` | Local environment created | PASS |
| backend: `.venv/bin/python -m pip install -r requirements.txt` | Successful install; FastAPI 0.162.0, Uvicorn 0.54.0 resolved within declared ranges | PASS |
| frontend: `npm install` | Added 33 packages, audited 34; zero vulnerabilities reported | PASS |
| frontend: `npm run build` | Vite 6.4.5 compiled 10 modules; build completed in 286 ms | PASS |
| backend: `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m unittest discover -s tests -v` | All 10 existing model/search tests passed | PASS |

No lockfile existed initially. npm created `frontend/package-lock.json`; no existing lockfile was replaced. No manifests or version ranges were changed, no global packages were installed, and no upgrade commands were run. Generated artifacts include backend/.venv, frontend/node_modules, frontend/dist, and the application SQLite file. The tests use disposable databases.

### Live services and browser limitation

Backend command: `.venv/bin/python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000` from backend/. Frontend command: `npm run dev` from frontend/. Actual URLs: http://127.0.0.1:8000 and http://localhost:5173/. Both services started successfully, were stopped, then restarted using the same commands and database. They were left running after verification.

Browser tool attempted: `mcp__cua_repl`, `cua.getState()`, then runtime reset and retry. Both attempts failed before browser control with “failed to start Node runtime: No such file or directory (os error 2).” Therefore UI interactions, browser loading/rendering, browser refresh, and screenshots are **NOT VERIFIED IN BROWSER**. HTTP responses alone are not treated as browser evidence.

HTTP requests used Python urllib through `http://localhost:5173/api/...`, exercising the configured Vite-to-FastAPI proxy. The Vite root returned HTTP 200 HTML containing QuikTrip, and proxied health returned HTTP 200 with status ok. This verifies serving/proxying, not rendered Vue behavior.

### Observed live API and database results

Baseline booking IDs: B001, B002, B003, B004, B005, B006. Baseline counts: hotels 8, trips 12, users 6, bookings 6. Selected actual seeded user U006 and trip T001 (Harbor Lantern Hotel / H001).

Retained cancelled test booking: `B8854cb020e2648b490a01cb8e5dbaa7b`.

Deleted second test booking: `Bf5e78f73229c47639b55a18642527302`.

| Action | Exact observed result | Status |
| --- | --- | --- |
| Search Harbor Lantern Hotel | HTTP 200; H001 with T001, T009 | PASS (API) |
| Search Maple Square Inn | HTTP 200; H002 with T002, T010 | PASS (API) |
| Search NoSuchHotelXYZ | HTTP 200; empty hotels array | PASS (API) |
| Blank search | HTTP 400, “Enter a hotel name.” | PASS (API) |
| Invalid user reference | HTTP 404, “user_id not found: missing-verification-user”; no booking created | PASS (API) |
| Invalid status body against B001 | HTTP 422, “Input should be 'cancelled'”; B001 unchanged | PASS (API) |
| Create first test booking | POST HTTP 201; first ID above; U006/T001, confirmed, booked_on 2026-10-31 | PASS (API) |
| Read first booking | GET HTTP 200; new ID present in joined history | PASS (API) |
| Cancel first booking | PATCH HTTP 200; same ID retained with status cancelled | PASS (API) |
| Create/read second test booking | POST HTTP 201; second ID above present in history | PASS (API) |
| Delete second test booking | DELETE HTTP 204; subsequent history excludes second ID | PASS (API) |
| Re-fetch history before restart | First ID cancelled, second absent | PASS (API) |
| Stop and restart both actual servers | Uvicorn and Vite stopped, restarted successfully on same URLs | PASS |
| Query after restart | Proxied history HTTP 200; first ID cancelled, second absent; frontend HTML HTTP 200 | PASS (API) |
| Direct SQLite comparison after restart | All original rows exactly equal baseline; first test row cancelled; second absent; seed marker complete; foreign_key_check empty | PASS |
| Browser CRUD and refresh | Browser control unavailable; no UI evidence claimed | NOT RUN |

After restart counts: hotels 8, trips 12, users 6, bookings 7. All six original booking IDs and every original field remain unchanged. The extra row is the retained cancelled test booking, not a duplicated seed. Only the second newly created test booking was deleted. The first test booking remains deliberately; it was not silently cleaned up. Direct read-only SQLite queries corroborated API results, independent of frontend state/cache.

### Remaining browser steps and screenshots

1. Open http://localhost:5173/; choose Demo Traveler 6 (U006). Confirm the retained test ID above is cancelled and the deleted ID absent. Search Harbor Lantern Hotel and verify T001/T009 rows.
2. For actual UI CRUD evidence, click Book demo stay for T001, record the fresh ID, and verify confirmed history. Click Cancel on this new ID and verify the row stays cancelled. Create a separate new booking, record it, then Delete only that new booking and confirm it disappears. Never mutate B001–B006 or any unrelated booking.
3. Refresh the browser, reselect U006, and verify those states. Restart both servers against the same database, reload/reselect U006, and verify again. Do not delete/reset the database.

- [UI screenshot placeholder 1: user creates a booking and confirmed history shows its new ID]
- [UI screenshot placeholder 2: user cancels that booking and the same ID remains cancelled]
- [UI screenshot placeholder 3: user deletes a separate test booking and resulting history shows it absent]

Services remain running. Stop this verification's services using Ctrl+C in their attached terminal sessions, or ask the agent to stop them (backend session 21322, frontend session 54517). Do not terminate unrelated processes.

Files changed by this verification: report.md Verification section and handoffs/current.md; new frontend/package-lock.json. Generated local environment/build/database artifacts are listed above. Application source, manifests, supplied CSVs, and unrelated documentation were preserved. Existing report sections below retain their historical wording; where they describe earlier unverified work or the old folder name, the observed state in this Verification section supersedes those earlier status statements.

## Project context and next steps

Part 2 persistent booking CRUD is implemented with Part 1 search preserved. No optional bonus was added. Changes are not yet validated in a running FastAPI/Vue environment. Next: authorize/setup dependencies using README, run npm run build, execute the live UI and server-restart steps above, capture the three screenshots, and compare against any additional rubric. Node 25.6.0 is installed whereas README recommends Node 22 LTS; build compatibility remains unverified.

Keep the SQLite file across restarts; deleting it discards changes and causes a fresh seed. Default file is backend/data/quiktrip.sqlite3, ignored by Git. QUIKTRIP_DB can select another persistent file. No automatic schema migration, pagination, authentication, or user/hotel/trip administration UI is included. Demo traveler selection is not security. Newly created booked_on uses the server's local date. Root-folder rename to QuikTrip remains outstanding and needs coordinated parent-directory access. No push, merge, or submission without user approval.
