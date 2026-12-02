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

## Assignment 2 Part Two

- Use branch `assignment2_part2_in_class`; the Part One published checkpoint stays intact.
- `local_hotels.py` owns additive saved-hotel/ZIP/night tables; keep the original Assignment 1 tables and records unchanged.
- Demo nights are October 10–14, 2026, initially 10000 cents and 20 rooms. Label them simulated course data; preserve edits on repeated saves.
- Local-first lookup must stop on a database error. Only a successful empty lookup permits calling the frozen Part One discovery endpoint.
- `chatbot.py` owns the two-request model workflow and the SQLite read-only sandbox. Never expose model credentials or allow model writes, original-table reads, external access, or unbounded queries.
- Recompute dated stay totals from canonical stored nights; checkout is excluded and missing/unavailable nights cannot establish availability.
- Use temporary databases and labeled model mocks for destructive/failure checks. Distinguish them from live model-call evidence. Do not claim a manual student database-viewer checkpoint or recorded demo that the student has not supplied.

- The student switched to the free OpenRouter/Nemotron option after OpenAI reported exhausted credits. Keep provider keys separate, require an explicit :free OpenRouter model, and never add a paid fallback.
