# Assignment 2 Part One — QuikTrip Live Hotel Discovery

**Status: implementation, automated checks, live API/browser verification, and student-confirmed layout/sharing checks complete.** The report links the assessed code, mockup, evidence, and demonstration below. The student must upload this final report to Canvas; no Canvas submission has been performed.

## Project access and setup

Repository: [qah5030/QuikTrip](https://github.com/qah5030/QuikTrip). **Assessed application commit: [09025c4e3f774d23492a82d1bb3ee429243d6bdb](https://github.com/qah5030/QuikTrip/commit/09025c4e3f774d23492a82d1bb3ee429243d6bdb).** Subsequent report-only commits document this application checkpoint; no application behavior changed in those report commits. **Repository visibility is private. The instructor must already have collaborator access, or the student must grant access before submission.** Instructor access was not independently verified.

The separate `frontend/` Vue app and `backend/` FastAPI/SQLite app continue the existing classroom project. Original sample records, hotel-name search, and simulated booking history remain available. Previous reports and videos concern the earlier assignment and are not evidence of this new live feature.

Prerequisites and initial installation are in [README](../../README.md). This workspace already had working Python/FastAPI/Uvicorn and Vue/Vite dependencies. The student explicitly approved `npm install leaflet@1.9.4`; it completed with zero reported vulnerabilities and updated the frontend manifest/lockfile. No Python dependency was added. For a fresh frontend checkout, use `npm ci`.

Configure the key locally: copy `backend/.env.example` to `backend/.env`, replace the placeholder with a Geoapify key, and keep `.env` untracked. An existing backend `GEOAPIFY_API_KEY` environment variable takes precedence. Do not put the key in Vue or Vite configuration.

From `backend/`:

```sh
SSL_CERT_FILE=/etc/ssl/cert.pem .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

From `frontend/` in another terminal:

```sh
npm run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Open `http://127.0.0.1:5173/`. Vite proxies `/api` to FastAPI. Production hosting would need an equivalent proxy; deployment is outside this assignment. Preserve the existing SQLite file. Verification in this session used a separate temporary database, not the user's saved bookings.

## Research notes and decisions

Research date: December 2, 2026. API documentation and the existing QuikTrip app were inspected before implementation; Google Hotels supplied a supplemental interface review after the initial implementation.

| Source | Useful pattern or information | Weakness, omission, or scope difference | Decision |
| --- | --- | --- | --- |
| Existing QuikTrip frontend and README | Clear labels, loading feedback, and separate simulated booking history | Hotel-name search over supplied records does not discover live nearby hotels | Add a dedicated discovery component and route while preserving classroom flows |
| [Google Hotels](https://www.google.com/travel/hotels) — inspected in the signed-in browser | Search controls above hotel cards and a map; result count; explicit map/list controls | Date, price, rating, and availability controls imply data beyond this assignment's location source | Adopt readable result cards and a connected map; omit unsupported commercial claims. Do not automatically use the traveler's position |
| [Geoapify forward geocoding](https://apidocs.geoapify.com/docs/geocoding/forward-geocoding/) | Postcode lookup, country filtering, and returned postcode/type | A returned location alone does not prove the exact requested ZIP was resolved | Request U.S. postcodes and require exact ZIP, country, postcode result type, and usable point |
| [Geoapify Places](https://apidocs.geoapify.com/docs/places/) | Hotel category, circle filter, provider IDs, coordinates, result limits | Coverage and fields vary; place records do not establish bookable rooms | Query a 5,000-meter circle, cap at 50, retain IDs, disclose omissions/limits, and avoid invented prices or ratings |
| [Leaflet 1.9.4 reference](https://leafletjs.com/reference-1.9.4.html) | Map layers, numbered custom markers, popups, events, keyboard access | Keyboard popup opening alone does not synchronize Vue selection | Use one selected provider ID and explicit Enter/Space handling for both representations |
| [OSM tile policy](https://operations.osmfoundation.org/policies/tiles/) | HTTPS tile endpoint, visible attribution, normal browser caching | Tile availability is best effort; bulk downloading is inappropriate | Use standard browser tile requests, retain attribution, and show imagery failure feedback |
| [Geoapify usage/pricing](https://www.geoapify.com/pricing/) | Free-plan availability, request/credit limits, attribution requirements | Quotas can interrupt searches | Backend-only key, explicit submissions rather than per-keystroke search, and labeled quota simulations |

Booking.com was also attempted through the web reader but returned a verification/JavaScript gate. No interface behavior is attributed to that blocked read. No prices or hotel details from research were copied into discovery results.

## Early mockup and implementation changes

[Early mockup](../../docs/assignment2-part1/early-mockup.svg), prepared before implementing the discovery frontend:

![Early discovery layout](../../docs/assignment2-part1/early-mockup.svg)

The mockup specifies a ZIP form, list/map pairing, a 5 km circle, missing-field labels, loading/results/empty states, separate invalid/unresolved/failure feedback, and a stacked mobile layout. Implementation retains those choices and adds a selected-hotel announcement, numbered marker labels, selected-marker emphasis, focus transfer to the matching list button, result-limit/omission disclosures, and a tile-error message. The mobile CSS is implemented. The automated resize attempt did not establish an actual narrow viewport; the student subsequently confirmed that the phone-width layout works. That confirmation is student-reported evidence, not an agent-observed narrow-layout test.

## Implementation and MVC

- **Model/provider adapter:** [discovery.py](../../backend/app/discovery.py) owns Geoapify requests, exact ZIP checks, normalization, deduplication, and straight-line distance/radius checks. Coordinates must be finite and within valid latitude/longitude ranges. Missing names/addresses receive honest labels; records without valid coordinates or IDs are omitted and counted.
- **Controller:** [controllers.py](../../backend/app/controllers.py) exposes `GET /api/discovery?zip=02108`. Invalid input is HTTP 400; unresolved ZIP is 404; upstream failures are 502; unconfigured keys/rate limits are 503. Errors have `detail.code` and `detail.message`, rather than a false successful empty result.
- **View:** [Discovery.vue](../../frontend/src/Discovery.vue) manages form states, list/map display, selection, focus, and announcements. Geoapify calls and credentials stay on the backend. Leaflet loads OpenStreetMap imagery without a client key; provider/data attribution remains visible.

External records contain `place_id`, name, optional address, latitude, longitude, and computed `distance_m`. The response also carries center ZIP/label/coordinates, radius, limit, limit-reached flag, and omission count. These records are separate from the original sample Hotel model, which requires a nightly rate. No fabricated rate or database migration is needed for Part One. The 5 km circle is centered on the resolved provider point, not the browser location or every address in the ZIP area. Result counts are not an exhaustive inventory.

[AGENTS.md](../../AGENTS.md) records MVC responsibilities and the check/action/verify loop. The new assignment's requested Geoapify access supersedes the earlier project's prohibition on external services for the original classroom task.

## Verification record

Observation date: **December 2, 2026, Eastern Time**. Live ZIP/search evidence: **PASS — ZIP 02108, December 2, 2026**, following local key configuration and the certificate correction described below. `02108`, `00000`, `10001`, and `99999` below are fixture controls, not assertions about actual hotels or real postal resolution. OpenStreetMap imagery loaded in the browser; that is independent of live Geoapify verification.

Commands:

```sh
# From backend/
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m unittest discover -s tests -v
# From frontend/
npm run build
# From project root
git diff --check
```

| Input/action | Expected | Observed | Status |
| --- | --- | --- | --- |
| Backend suite | Original behavior plus discovery checks pass | 20 tests passed: 10 original and 10 discovery/controller checks | PASS |
| Production build | Vue and Leaflet bundle successfully | Vite compiled 16 modules successfully | PASS |
| Diff whitespace check | No whitespace errors | `git diff --check` clean | PASS |
| Blank ZIP in browser | Specific validation, no provider search | Five-digit input alert displayed | PASS |
| `02108`, normal backend without key | Configuration failure, not empty success | HTTP 503 and explicit missing-key alert | PASS |
| `02108`, fixture backend | Loading then provider-shaped records and matching markers | Loading observed; three fixture records and numbered markers displayed; missing name/address labels visible | PASS — FIXTURE |
| List button / Enter | Matching popup, selected marker, selected list item | Selection and popup synchronized | PASS — FIXTURE |
| Marker click / keyboard Enter | Matching list item selected and focused | Correct name announced and corresponding list button focused/pressed | PASS — FIXTURE |
| `00000`, fixture backend | Unresolved ZIP and cleared previous results | HTTP 404 and unresolved alert, no old hotel markers | PASS — FIXTURE |
| `10001`, fixture backend | Successful empty result, distinct from failure | HTTP 200, zero hotels, explicit no-displayable-results message | PASS — FIXTURE |
| `99999`, fixture backend | Rate-limit failure, no false no-results state | HTTP 503 and labeled quota/rate-limit alert | PASS — FIXTURE |
| Wrong ZIP/country/type from geocoder | Never query Places for substituted location | Mock tests reject all three mismatches before Places | PASS — MOCK |
| Invalid IDs/coordinates, duplicates, missing fields | Honest omission/fallback and deduplication | Mock tests verify omissions, fallback, one entry per ID, radius enforcement | PASS — MOCK |
| Upstream 403/429/500, timeout/offline, malformed payload | Sanitized failure, not successful empty search | Mock tests return specific failure codes without key disclosure | PASS — MOCK |
| Existing `Harbor Lantern` search | H001 and supplied T001/T009 stays still visible | Browser displayed the original hotel/trip table and booking history | PASS |
| Phone-width layout | List above map with usable controls | Automated resize was inconclusive; student subsequently stated “the phone width layout works” | PASS — STUDENT CONFIRMATION |
| Live Geoapify search and response correspondence | Exact U.S. ZIP, valid center, returned hotel fields match the UI | ZIP 02108 resolved to Beacon Hill, Boston at 42.357585237, -71.06593173. Returned 50 hotels; none omitted; cap warning visible. Beacon Hill Hotel and Bistro and Churchill at Boston View matched API names/addresses/coordinates and selected map/list state | PASS — LIVE |
| New screen-recorded live demo | Recording playable and shared by link | Kaltura playback confirmed at 01:52 in the signed-in student session. Student confirmed the video is unlisted; sampled list/map selection visible. Full narration and every gesture were not reviewed | PLAYBACK VERIFIED / SHARING STUDENT-CONFIRMED |

Evidence: [fixture selection](../../docs/assignment2-part1/evidence/fixture-map-selection.jpg), [unconfigured service](../../docs/assignment2-part1/evidence/missing-key.jpg), [empty](../../docs/assignment2-part1/evidence/fixture-empty.jpg), [unresolved](../../docs/assignment2-part1/evidence/fixture-unresolved.jpg), and [rate limit](../../docs/assignment2-part1/evidence/fixture-rate-limit.jpg). These screenshots are browser evidence, not a screen-recorded demo.

For repetition, use the [fixed synthetic JSON](../../docs/assignment2-part1/fixtures/geoapify.json) and [test-only server](../../backend/tests/serve_discovery_fixture.py), following README. Production never imports the harness. This session isolated SQLite using `QUIKTRIP_DB`; no original database was reset. The initial fixture verification servers were stopped. After configuring the key, live FastAPI and Vite servers were started and left running for the student to record a demo. They use a temporary verification database, preserving the original saved bookings.

## Live follow-up verification after key configuration

The first real provider request returned HTTP 502/provider_unavailable. A credential-free HTTPS probe identified Python's missing default CA bundle: SSLCertVerificationError. No TLS checks were disabled. Using the existing `/etc/ssl/cert.pem` via `SSL_CERT_FILE` allowed the normal backend to make verified HTTPS requests; no package installation or persistent system setting was needed. This is the tested startup setting above.

The live response for `02108` resolved to **Beacon Hill, Boston, MA 02108, United States of America**, latitude **42.357585237**, longitude **-71.06593173**. It returned **50** hotels within the specified radius, with **0** omissions and the result-limit warning. This count is an observation, not a future test expectation. The first record had no supplied name and was honestly labeled Hotel name unavailable. The list also included Churchill at Boston View and Beacon Hill Hotel and Bistro. A hotel's own address may have a different ZIP while still being within the circle.

Live browser checks: Enter submitted 02108 and loading was observed. Selecting Beacon Hill Hotel and Bistro from the list selected its map marker and popup. Enter on Churchill at Boston View's marker selected its list button and moved focus to `discovery-hotel-1`; the marker and list both had pressed state. The cap notice was visible, and no search alert remained.

[Live normalized API response](../../docs/assignment2-part1/evidence/live-search-02108.json) (contains no API key) and [live browser screenshot](../../docs/assignment2-part1/evidence/live-search.jpg):

![Actual live hotel discovery](../../docs/assignment2-part1/evidence/live-search.jpg)

This screenshot and JSON establish live API/browser checks, not a completed screen-recorded demonstration. The student subsequently confirmed the phone-width layout and unlisted video setting. The instructor’s own account access has not been independently tested. The app is currently available at `http://127.0.0.1:5173/`. Stop the corresponding owned backend/frontend terminals when finished.

## AI disclosure and evidence log

Tool: OpenAI Codex; model family **GPT-6**, as identified by the session instructions. A more specific model variant was not exposed and is not invented. Tools used: shell/Python, npm, web documentation reader, browser automation, and PDF extraction/rendering. The writing-style lookup returned no suitable references. The student provided project location, approved Leaflet 1.9.4, and stated that no API key was available. AI assisted research, mockup, implementation, tests, browser checks, and this report; the student must review and understand the changes.

| Prompt/request or revision | Linked work/evidence | Result |
| --- | --- | --- |
| “complete part one of this assignment” with Canvas overview URL | Discovery model/controller/view links above | Implemented the supplied Part One scope without claiming live evidence |
| “ist402 folder” | Existing QuikTrip README, source, and original report inspected | Continued the hotel app; retained earlier classroom behavior |
| “Yes, install Leaflet 1.9.4”; “I don't have a key yet” | Manifest/lockfile, .env.example, labeled fixture harness | Installed approved library; no key or false live response added |
| Revised approach: bounds calculation failed during first fixture browser run | Discovery view `draw()` | Replaced unattached-circle bounds with the rendered search circle; stopped mislabeling map failures as request failures |
| Revised approach: marker Enter opened popup without selecting list item | Discovery view `choose()` and marker keydown handler | Added explicit Enter/Space selection and focus transfer; browser Enter check passed |
| Revised approach: optional TestClient required absent httpx2 | Discovery controller test | Used direct controller assertions and actual local HTTP/browser checks without adding another dependency |
| Revised approach: local development server retained stale transformed source | Restarted only agent-owned Vite process | Reloaded corrected code before final browser checks |

## Screen-recorded demonstration and final student checks

[Assignment 2.1 Hope — Penn State Kaltura](https://psu.mediaspace.kaltura.com/media/t/1_f94tmgjv)

The supplied MOV measures **112.1183 seconds**. Local AVFoundation frame extraction failed with Cannot Decode; the hosted Kaltura player later played successfully and showed a duration of 01:52. At the sampled 00:33 point, Churchill at Boston View was selected in the list with the same named map popup. At 01:03 the map and attribution were visible. The 01:33/01:43 samples showed a reduced browser window, though those samples did not establish the stacked phone-width breakpoint. This was sampled visual review, not a full frame-by-frame or narration review. The precise mouse/keyboard sequence is separately supported by the agent's live browser checks above.

The student subsequently confirmed: **“The video is unlisted and the phone width layout works.”** This provides student confirmation of sharing and the responsive check, distinct from the agent's observed tests. The signed-in owner playback check does not independently establish access using the instructor's account.

The 249 MB original video is hosted separately, not committed to GitHub. Keys, local .env files, databases, installed dependencies, and build outputs are excluded from the publication. The report and evidence are provided alongside the assessed application commit.

## Canvas submission

Upload this final `report.md` to **Assignment 2.1 Part 1 — Submission** and click **Submit Assignment**. Confirm Canvas displays the successful submission. No website deployment is required.
