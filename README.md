# QuikTrip — reconstructed Part 1

This branch was reconstructed after Part 2 was completed. It is a new Part 1-only checkpoint, not the original historical Part 1 commit. Main retains Part 2 and its database.

Vue in frontend/ sends a hotel-name search to Python FastAPI in backend/. Python reads the unchanged supplied backend/data/hotels.csv and trips.csv with utf-8-sig and joins trips to hotels by hotel_id. Search is trimmed and case-insensitive substring matching. Results retain source fields. Blank input returns 400; no matches returns an empty hotels array. No booking CRUD or SQLite is used on this branch. Users/bookings CSVs are preserved for later work.

## Run

Python 3.10+ and Node 22 LTS/npm recommended. From backend/:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

In frontend/:

```sh
npm ci
npm run dev
```

Open http://localhost:5173. Vite proxies /api to port 8000. Stop servers with Ctrl+C. To run alongside main, use backend port 8001 and configure an independent frontend proxy; do not stop or repoint the running Part 2 app silently.

## Checks

From backend/: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v`.
From frontend/: `npm run build`.

Search Harbor Lantern Hotel (H001, T001/T009), Maple Square Inn (H002, T002/T010), and Hotel Tranzevania (no results). The classroom dates are historical and are not filtered out. No real availability, payments, authentication, or bonus features.
