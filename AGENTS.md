# QuikTrip

# Project rules

- Use Vue for the frontend, Python for the backend, and FastAPI for communication between them.
- Keep `frontend/` and `backend/` as separate folders.
- Preserve the supplied demo travelers, hotel records, and simulated bookings. No real payments or bookings. Assignment 2 permits Geoapify geocoding/Places through FastAPI and OpenStreetMap tiles in Leaflet; do not reuse the backend key in Vue.
- Limit scope to hotel stays: browsing hotels, booking stays, and viewing booking history.
- Keep the UI simple and readable.
- Keep the code independently authored and easy to understand.
- Do not install dependencies unless requested.

<!-- postman-cli:installation:start -->
Postman CLI is installed on this device, and can be used for API Engineering work.
<!-- postman-cli:installation:end -->

## Assignment 2 MVC and verification

- Model/adapter: `backend/app/discovery.py` owns provider requests, exact U.S. ZIP matching, coordinates, radius filtering, and external-place normalization. External places never require a fabricated sample nightly rate.
- Controller: `backend/app/controllers.py` maps validated discovery results/errors to JSON and HTTP status codes.
- View: `frontend/src/Discovery.vue` owns loading/error/result presentation and synchronized Leaflet/list selection. Existing SQLite models and classroom flows remain separate.
- CHECK the existing environment before adding dependencies; explain the exact installation and obtain student approval, then TAKE ACTION and VERIFY. Leaflet 1.9.4 was explicitly approved on 2026-12-02. Further dependencies still require approval.
- For verification: run backend unittest discovery from `backend/`, build from `frontend/`, operate the browser, compare expected and observed behavior, fix in-scope failures, and repeat the relevant checks.
- Clearly distinguish synthetic fixture runs from live provider evidence. Never claim a live search, recording, or narrow-layout check that was not observed. Never commit `.env`.
