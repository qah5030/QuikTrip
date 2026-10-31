# Quik Trip

Quik Trip is a hotel stays booking app for browsing hotels, simulating bookings, and viewing booking history for demo travelers. The interface uses Vue, and the Python backend exposes a FastAPI API.

## Project structure

```text
backend/
  app/main.py          # API, demo hotels and travelers, in-memory bookings
  requirements.txt
frontend/
  src/App.vue         # Hotel browsing, booking form, and history
  src/style.css
  vite.config.js      # Development proxy to the backend
AGENTS.md             # Project rules
```

## Backend setup

Requires Python 3.10 or newer. Dependencies have not been installed. When ready, run from the project root:

```sh
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

On Windows, activate with `.venv\Scripts\activate` instead. API documentation is available at <http://127.0.0.1:8000/docs> while the backend runs.

## Frontend setup

Requires Node.js 22 LTS and npm. In a second terminal, from the project root:

```sh
cd frontend
npm install
npm run dev
```

Open the local URL printed by Vite (normally <http://localhost:5173>). Keep both servers running. Vite forwards `/api` requests to the backend on port 8000. `npm run build` creates the frontend production bundle; production hosting must separately route `/api` to FastAPI.

## Try the demo

Select a demo traveler, browse the hotels, choose a hotel and future stay dates, then select **Book demo stay**. The booking appears in that traveler's history. Rates and totals are illustrative USD amounts with no taxes or fees.

No supplied traveler dataset was present in the starting folder, so `backend/app/main.py` includes clearly marked placeholder travelers to replace with the supplied demo travelers. Booking history starts empty. Bookings are stored in memory and disappear whenever the backend restarts or reloads. Demo traveler selection is not authentication.

No real payments, reservations, or external services are used. This starter is limited to hotel stays, bookings, and history.

## API endpoints

- `GET /api/health`: health check
- `GET /api/travelers`: demo travelers
- `GET /api/hotels`: available demo hotels
- `GET /api/bookings?traveler_id=1`: a traveler's simulated booking history
- `POST /api/bookings`: simulate a booking with `traveler_id`, `hotel_id`, `check_in`, `check_out`, and `guests`
