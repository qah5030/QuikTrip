# QuikTrip — Part 1 Report

## Repository and commit

Inspected the existing workspace at `/Users/queronhopejr/Documents/Organized Files/Classes/IST 402/Quik-Trip`, its full file inventory, AGENTS.md, README, backend/frontend source and configuration, and the supplied ZIP's README and CSV headers/records. The folder contained an existing Vue/FastAPI starter; it was not empty. Git reported that this directory and its parents are not a Git repository. No commit hash, branch, remote, or GitHub URL is available. No repository was initialized, and nothing was committed, pushed, or submitted.

The active application name is QuikTrip. The physical root remains `Quik-Trip`; renaming it to `QuikTrip` is outstanding because the parent directory is outside the writable workspace. Original instructor materials and archived starter files retain their original names/text.

## Implementation

Vue and Python FastAPI remain in separate `frontend/` and `backend/` folders and communicate through JSON. `GET /api/hotels/search?q=...` performs trimmed, case-insensitive hotel-name substring search in Python. It reads `hotels.csv` and `trips.csv` using `utf-8-sig`, joins on `hotel_id`, and returns matching hotel fields with nested trip records. IDs and supplied rates remain text. No-match responses contain an empty hotel array; blank searches receive HTTP 400; unreadable data receives HTTP 500.

The page has a hotel-name input, Search button, and plain table with hotel ID/name, city/state, nightly rate in USD, trip ID/name, check-in, and check-out. It distinguishes initial, loading, error, and no-results states. Vue performs no search filtering or joining.

The supplied pack contains 8 hotels, 12 trips, 6 users, and 6 bookings. Primary IDs are unique and all hotel/user/trip foreign keys resolve. All seven pack files were copied byte-for-byte into `backend/data/`; users and bookings are reserved for later work. The original demo API, Vue component, and README are preserved under `docs/starter/` and are not active. Placeholder records and booking controls were removed from the active implementation.

Changed existing files: `AGENTS.md`, `README.md`, `backend/app/__init__.py`, `backend/app/main.py`, `frontend/package.json`, `frontend/index.html`, `frontend/src/App.vue`, `frontend/src/style.css`.

Added files: `backend/app/search.py`, `backend/tests/test_search.py`, seven files under `backend/data/`, three preserved files under `docs/starter/`, and this `report.md`. Existing requirements, Vite configuration, entry point, and .gitignore remain in place. This list is a filesystem comparison to the inspected starter, not a Git diff.

## Verification

Checks performed on October 31, 2026:

- Four unittest methods passed using Python 3.13.4 from `backend/`: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v`. They cover both supplied matching hotel names and their exact joined trip IDs, no match, trimmed/case-insensitive partial matching, and blank-input rejection.
- An initial invocation from the root failed because `app` was not on the import path. Re-running from the documented `backend/` working directory passed.
- Python source parsed successfully with `ast.parse`; package.json parsed successfully.
- Node syntax checks passed for the frontend entry point, Vite configuration, and the extracted Vue script block. These are not Vue template compilation or browser checks.
- All seven copied pack files matched the ZIP byte for byte.

| Search term | Expected | Observed in backend search tests |
| --- | --- | --- |
| Harbor Lantern Hotel | H001 with T001 and T009 | Exact hotel/trip IDs matched |
| Maple Square Inn | H002 with T002 and T010 | Exact hotel/trip IDs matched |
| NoSuchHotelXYZ | No hotels or trips | Empty list returned |

The search tests call the actual CSV search function, not a mocked dataset. HTTP responses, frontend build, browser rendering, and screenshots were not verified. FastAPI, Uvicorn, and httpx were unavailable in the selected interpreter; frontend dependencies were absent. No dependencies were installed and no services were launched.

Manual browser steps after approved dependency setup: start the backend and frontend using README commands; open the Vite URL; enter each table term and click Search. Confirm two rows for each matching hotel and the explicit no-results message for the third term. Also submit whitespace and confirm “Enter a hotel name.” Capture screenshots below.

- [Screenshot placeholder: Harbor Lantern Hotel results — T001 and T009]
- [Screenshot placeholder: Maple Square Inn results — T002 and T010]
- [Screenshot placeholder: NoSuchHotelXYZ — explicit no-results message]

## Project context and next steps

The user's explicit Part 1 requirements govern hotel-name search; the pack guide's city-search examples are reference material, not an instruction to change scope. No separate full rubric was supplied. All supplied trips are historical as of verification; the app deliberately displays them without changing dates or implying live availability. No invented guest counts, ratings, availability counts, payments, or booking totals are shown.

Remaining work: install dependencies only when authorized; run the frontend build and live HTTP/browser checks; capture the three screenshots; coordinate the root-folder rename to QuikTrip; compare against any additional instructor rubric. The documented Node recommendation is 22 LTS; the installed runtime was Node 25.6.0, so compatibility remains unverified.

Part 2 SQLite persistence and CRUD, booking/history implementation, and optional bonus work are deferred. No external services, real reservations, or payments were introduced. Approval is required before pushing or submitting.
