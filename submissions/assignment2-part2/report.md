# Assignment 2 Part Two — Local Hotel Storage and SQL RAG

**Status:** local storage, two-request chatbot implementation, live Nemotron success/no-match checks, and live browser verification are complete. The student supplied the Part Two recording linked below; playback and sampled visual evidence were verified on December 4, 2026. The database edit/commit/refresh check was subsequently completed by Codex at the student's explicit request on December 4, 2026, with the actor and method disclosed below. This does not claim a student-performed DB Browser session.

## Project access and configuration

Repository: [qah5030/QuikTrip](https://github.com/qah5030/QuikTrip). Feature branch: `assignment2_part2_in_class`, created from the published Part One checkpoint `fcb813314e66b0f05345afb15c11c537c7885e33` before Part Two changes. **Assessed Part Two application commit: [57e28a65beff0de88acf752fdf0529d28d2ae2e0](https://github.com/qah5030/QuikTrip/commit/57e28a65beff0de88acf752fdf0529d28d2ae2e0).** The subsequent report-only commit does not change application behavior. The repository is private; instructor collaborator access must be established separately. Part One's implementation, evidence and submission report remain preserved.

Use [README](../../README.md) for dependency setup. No additional dependencies were installed for Part Two. Both provider adapters use standard-library HTTPS. The currently selected option is **OpenRouter with `nvidia/nemotron-3.5-super-vl:free`**. It was listed as free with structured-output support in the live OpenRouter model registry on December 2, 2026. The original OpenAI attempt using `gpt-5-mini` returned `credit_balance_exhausted`; the student explicitly requested another allowed provider. That failure is not a successful model demonstration.

Store `OPENROUTER_API_KEY` and `GEOAPIFY_API_KEY` on separate lines in `backend/.env`. A non-placeholder OpenRouter key automatically selects OpenRouter unless `LLM_PROVIDER` explicitly overrides it. `OPENROUTER_MODEL` can choose a currently available structured-output-capable free Nemotron model. The adapter requires `:free` and never silently selects a paid model. OpenAI remains an optional adapter with its own separate key; its key is never sent to OpenRouter. `.env`, databases, installed dependencies, and build outputs remain ignored.

Backend, from `backend/`:

```sh
SSL_CERT_FILE=/etc/ssl/cert.pem .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Frontend, from `frontend/`:

```sh
npm run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Open `http://127.0.0.1:5173/`. The per-process CA setting uses this Mac's existing certificate store and keeps TLS verification enabled. The real database is `backend/data/quiktrip.sqlite3`; `QUIKTRIP_DB` can override it. Keep that file across restarts.

## Research and early design

The October 1 [local-storage tutorial](https://psu.instructure.com/courses/2484533/pages/in-class-activity-local-hotel-storage-and-manual-verification) was read before implementation. It specifies provider IDs, nullable names/addresses, coordinates, separate searched-ZIP associations, five dated demo nights, Add/Remove, local-first lookup, and a student-performed database-edit checkpoint. The revised [assignment overview](https://psu.instructure.com/courses/2484533/pages/assignment-2-overview-hotel-discovery-with-public-apis) adds the SQL-RAG chatbot; the tutorial's no-chatbot stopping point applies to its separate graded activity, not this revised Part Two.

| Source | Finding / limitation | Adopted decision |
| --- | --- | --- |
| Existing QuikTrip and Part One research, including Google Hotels | A clear list/map pairing and visible result source help distinguish a saved subset from a live area search; commercial price/booking patterns would overstate this source | Preserve synchronized selection, label API versus saved results, and isolate fictional nightly data from the original booking tables |
| [OpenRouter API](https://openrouter.ai/docs/api/reference/overview) and [structured outputs](https://openrouter.ai/docs/guides/features/structured-outputs) | Chat Completions and JSON-schema outputs are available, subject to model/provider support | Send backend-only requests with strict schemas and require parameter support; validate SQL and recommendations separately |
| [Free variants](https://openrouter.ai/docs/guides/routing/model-variants/free) and [live model registry](https://openrouter.ai/api/v1/models) | Free-model access has availability and quota limits | Pin an explicit free Nemotron model, retain honest failure states, and record the returned model IDs in live traces |
| [OpenAI structured outputs](https://developers.openai.com/api/docs/guides/structured-outputs) and [error codes](https://developers.openai.com/api/docs/guides/error-codes) | Structured syntax does not prove business correctness; exhausted credits differ from transient throttling | Keep canonical nightly validation on the backend; distinguish billing/quota from rate limits; preserve the failed OpenAI approach in the evidence log |
| [SQLite authorizer](https://www.sqlite.org/c3ref/set_authorizer.html) and [query_only](https://www.sqlite.org/pragma.html#pragma_query_only) | Read access and functions can be restricted in addition to opening the database read-only | Use independent read-only connections, an authorizer, bounded results, and execution/output budgets |

[Early mockup](../../docs/assignment2-part2/early-mockup.svg) was created before Part Two implementation. It shows local-first search, Add/Remove, simulated nightly records, a natural-language question form, loading/answer/no-match/insufficient-data/failure states, and an expandable query/retrieval trace. The implementation adds canonical date/room/total cards, provider configuration feedback, and separate model-request metadata. It keeps the original classroom application below the new assistant.

![Early Part Two mockup](../../docs/assignment2-part2/early-mockup.svg)

## Storage and MVC

[local_hotels.py](../../backend/app/local_hotels.py) owns additive, repeatable tables:

- `saved_hotels`: exact provider `hotel_id` primary key; nullable name/address; required valid latitude/longitude. Snapshot values are preserved on repeated saves.
- `saved_zip_context`: five-digit ZIP, returned label and center coordinates.
- `saved_hotel_zips`: unique hotel/ZIP association with foreign keys.
- `demo_hotel_nights`: unique hotel/date, nonnegative integer cents and rooms; defaults 10000 cents and 20 rooms. Saves create October 10–14, 2026 only. These are **simulated course data**, not provider prices or inventory.

Repeated saves do not duplicate rows or overwrite edited rates/availability. Removal deletes the selected hotel and its related ZIP links/nights together; unrelated records remain. Orphaned ZIP contexts are cleaned up. Startup migration does not change the original Assignment 1 tables. The real database's original counts remain 8 hotels, 12 trips, 6 users, and 8 bookings; every original row was compared with a pre-change snapshot and remained equal.

[controllers.py](../../backend/app/controllers.py) owns validated local save/search/status/delete and chat endpoints. [Discovery.vue](../../frontend/src/Discovery.vue) owns Add/Remove and source labels. A ZIP search requests local results first: a nonempty saved result uses stored context; only a successful empty lookup calls the frozen `/api/discovery`. A local error does not become an empty success. Saved status is checked against SQLite after refresh. Rates/rooms are read from dated database rows. The original Part One discovery adapter and its API response contract are unchanged.

## Two-request SQL RAG

[chatbot.py](../../backend/app/chatbot.py) implements:

1. Send the natural-language question, the four new table schemas, available date/count context, and query rules to the chosen model. The first structured response proposes SQL, dates, room count and rationale.
2. Validate and execute the proposal using a separate SQLite `mode=ro` connection plus `query_only`. An authorizer allows reads of only the four new tables and a small function allowlist. Original travelers/bookings, schema access, writes, extensions, attachments, recursive CTEs, comments and multi-statements are denied. Retrieval has a 30-row cap, SQL/output-size limits, and an execution step/time budget.
3. Resolve returned IDs to canonical stored hotel/night records. For a dated stay, require every requested night and enough rooms. Exclude checkout. Recalculate total cents as the sum of each included night's per-room rate multiplied by requested rooms. Missing dates are not treated as available.
4. Send the original question and those limited canonical records in a **second model request**. Require a grounded status, explanation, and recommendation IDs; reject IDs outside retrieval. Empty records must not become a successful recommendation.
5. [HotelAssistant.vue](../../frontend/src/HotelAssistant.vue) shows the response with authoritative local date/night/room/total cards and an expandable trace: question, plan/SQL, checked rows, canonical records, omitted-incomplete count, and completed model response IDs/models/usage. Credentials and request headers are never included.

This is SQL-based retrieval, not a vector database. The remote model cannot connect to SQLite, change records, or make a booking. The natural-language query's semantic match still needs expected-versus-observed checks; the sandbox does not prove that every valid SELECT correctly interprets every possible question. Broad results are capped and not exhaustive.

## Verification — December 2, 2026

| Action / input | Expected | Observed | Evidence scope |
| --- | --- | --- | --- |
| Backend unittest suite | Existing and new checks pass | 39 tests pass | Automated; temporary mutation databases |
| Frontend build | Vue/map/assistant compile | Vite builds 17 modules | Production compile |
| Empty local ZIP 02108 → search | Successful empty lookup permits provider request | Local GET 200, then frozen discovery GET 200; API label and live hotels visible | Live Geoapify + browser/server log |
| Add Beacon Hill Hotel and Bistro and Churchill at Boston View | Exact saved IDs, accurate status, five default dates each | Both saved in UI; repeated ZIP displayed two saved hotels and simulated nightly rows | Live API records saved locally |
| Remove Churchill | Its links/nights removed; Beacon retained | HTTP 204, then one saved result after refresh | Browser + SQLite |
| Map keyboard selection on saved Beacon hotel | Same list entry selected/focused | Matching pressed state; focus moved to `discovery-hotel-0` | Browser |
| Restart actual backend/frontend using the same DB | Beacon and five dates persist | Post-restart local GET returns one hotel, five nights, source local | Actual process restart + HTTP/SQLite |
| Duplicate save after edited rate | No duplicate or overwrite | Temporary DB preserves 500 cents/10 rooms for the edited date | Automated; not student manual DB editing |
| Multi-night/multi-room calculation | Oct 10–12 excludes checkout; 2 rooms totals $400 | Canonical test returns exactly Oct 10/11, 40000 cents | Automated |
| Missing night or zero rooms | Hotel cannot be shown available for full stay | Canonical checks exclude it | Automated |
| Mock successful question | Two model requests separated by checked retrieval | Fixture Hotels A/B show two nights and $200 each; trace contains query/retrieval and two mock IDs | Explicit mock model + synthetic data |
| Mock no-match | Second request grounds a clear no-match result | Browser shows No matching saved hotels and mock label | Explicit mock |
| Malicious model proposes DELETE | Reject before second request; DB unchanged | HTTP 422 feedback; fixed trace records one mock call and unchanged IDs | Explicit mock + mutation tests |
| Disallowed SQL variants | No writes or reads of original tables | DELETE/UPDATE/DROP/PRAGMA/ATTACH/schema/private-table/extension/recursive/multi-statement attempts rejected; original rows unchanged | Automated |
| Quota/offline/refusal/incomplete output | Clear failure without fabricated empty success | Transport tests pass; missing-key feedback verified in browser | Mocks plus browser configuration failure |
| Initial live OpenAI call | Complete query → retrieval → second response | Failed before a completed model response: `credit_balance_exhausted`; student selected OpenRouter | Actual live failure, not successful RAG |
| Live OpenRouter success / no-match | Two actual model responses and checked grounding | Success retrieved Beacon Hill and $200 for Oct 10/11; under-$1 query retrieved zero rows and returned no_matches. Both workflows completed two real Nemotron calls, each reporting zero cost | LIVE MODEL + SQLITE |
| New Part Two recording | Accessible evidence for the new workflow | Kaltura link plays without signing in; duration 01:35. Samples show removal, API results, chatbot loading/answer, expanded evidence, and insufficient-data feedback | STUDENT RECORDING — SAMPLED REVIEW DEC 4 |
| Committed database edit and refreshed UI | Chosen nightly values survive commit and display in a new ZIP search | Codex changed October 10 to 5000 cents and 10 rooms, committed and reopened the DB, verified the API, and verified two browser searches including a full reload | PASS — AGENT-PERFORMED DEC 4 |
| Chatbot rereads edited nightly data | Two-night total changes to $150, checkout excluded | New live two-request answer and trace show $50 + $100, 10/20 rooms, and 15000 cents total | PASS — LIVE DEC 4 |

Evidence: [local-storage screenshot](../../docs/assignment2-part2/evidence/part2-local-storage.jpg), [mock answer](../../docs/assignment2-part2/evidence/part2-mock-answer.jpg), [rejected mock query](../../docs/assignment2-part2/evidence/part2-mock-rejected.jpg), [post-restart data](../../docs/assignment2-part2/evidence/local-after-restart.json), [actual OpenAI error](../../docs/assignment2-part2/evidence/live-model-error.json).

Repeatable data: [fixed synthetic JSON](../../docs/assignment2-part2/fixtures.json) and [exported mock traces](../../docs/assignment2-part2/evidence/mock-traces.json). Repeat from project root:

```sh
PYTHONPATH=backend PYTHONDONTWRITEBYTECODE=1 backend/.venv/bin/python -m unittest discover -s backend/tests -v
backend/.venv/bin/python backend/tests/repeat_part2_checks.py /tmp/part2-mock-traces.json
```

For UI mocks only: run `backend/tests/serve_part2_fixture.py` (temporary DB, port 8001) and Vite with `QUIKTRIP_BACKEND_URL=http://127.0.0.1:8001` on port 5174. ZIP 02108 uses synthetic saved records; questions containing `no-match` or `reject` select labeled failure cases. These harness processes were stopped after verification. The normal app runs on 8000/5173 and does not import the harness. OpenStreetMap map tiles remain separate browser requests.

## AI disclosure and revised approaches

OpenAI Codex, GPT-6 family as identified by the session, assisted research, mockup, implementation, tests, browser verification, and this report. A more specific coding-model variant was not exposed. Shell/Python, npm/Vite, official documentation tools, and browser automation were used. The application model is distinct from the coding assistant: initially configured `gpt-5-mini` (live quota failure); now free Nemotron through OpenRouter. Exact returned live model IDs belong in the successful request traces when available.

Selected prompt evidence: “lets get this done” followed the explicit list of revised Part Two requirements; the student selected OpenAI, configured its key locally, then selected “Switch to another allowed provider” after the exhausted-credit error. “resume” continued the same implementation. Keys were checked only for configuration and never printed.

Revised approaches: OpenAI's first live request failed due to exhausted credits, so the student chose the allowed free Nemotron option. The first broad error handler grouped HTTP 429 failures; inspection of the safe error code identified exhausted credits, and the handler now distinguishes quota from temporary rate limits. No repeated retry loop or paid fallback was added. Model mocks were used for controlled failure tests and clearly labeled, rather than represented as successful live calls. The pre-existing Mac CA correction is retained with full certificate verification.

## Remaining submission requirements

Live OpenRouter success and no-match checks are complete; the evidence below records the actual queries, rows, canonical nightly data, model IDs and response IDs. The assessed application commit is linked above; source and evidence are on the feature branch. The new Part Two demo URL has been supplied and sampled as documented below. The database-value change/check is now supported by real persisted database, API, browser and live-model evidence documented below. It was agent-performed at the student's explicit request, separate from both temporary-database tests and the student's earlier video. Follow the [demo checklist](../../docs/assignment2-part2/demo-checklist.md). The earlier Part One Kaltura recording does not show the new chatbot. Video playback without signing in was verified on December 4. Verify instructor access to the private repository, review the disclosed agent-performed verification, and submit this report to the separate Part Two Canvas assignment. No Canvas submission or deployment has been performed.

## Completed live Nemotron workflow

Observation date: December 2, 2026. Provider: OpenRouter. Returned model in all six successful observed responses: `nvidia/nemotron-3.5-super-vl:free`. Each response reported `usage.cost=0`; this records the observed free requests, not a promise of future availability or unlimited quota.

- **Success:** “Which saved hotels in ZIP 02108 have one room from October 10 to October 12, 2026 for under $250 total?” The model proposed a SELECT joining saved hotels, ZIP associations, and nights, filtering the dates, requiring two distinct nights and positive room counts, and applying the summed total budget. Checked retrieval returned Beacon Hill Hotel and Bistro. Canonical records contained October 10 and 11 at 10000 cents each, 20 rooms, and 20000 cents total. The second response recommended that retrieved hotel and labeled the course data simulated.
- **No match:** the same ZIP/stay/room request for less than $1 total produced a query with `SUM(nightly_rate_cents) < 100`. Retrieval returned zero rows. A second live response returned `no_matches` with no recommendations, rather than inventing a cheap hotel.
- **Browser success:** the actual `/api/chat` flow displayed loading, the grounded explanation, Beacon Hill's name/address, checkout-excluded dates, two dated rows, and $200. The evidence panel showed `query_validated=true`, one retrieved row, matching canonical records, and two distinct live response IDs.

[Live success JSON](../../docs/assignment2-part2/evidence/live-openrouter-success.json) · [Live no-match JSON](../../docs/assignment2-part2/evidence/live-openrouter-no-match.json) · [Live browser trace](../../docs/assignment2-part2/evidence/part2-live-browser-trace.json)

![Live two-request answer](../../docs/assignment2-part2/evidence/part2-live-answer.jpg)

The browser request's model response IDs were `gen-1796244463-VoFxGQMbqZefcqBQxyH6` and `gen-1796244475-WTsMF5AM5neVi71PfOt3`. The separate API success/no-match JSON files preserve their own distinct request IDs; these are separate real calls, not reused mock responses. Original Assignment 1 rows were compared again after live RAG and remained unchanged. Successful live tests and fixed mock rejection/failure checks are separate evidence.

## Student Part Two demonstration — reviewed December 4, 2026

[402 assign 2 pt 2 — Penn State Kaltura](https://psu.mediaspace.kaltura.com/media/t/1_9zq323lz)

The hosted player showed **01:35** duration and played while the page displayed **Log in here**, providing evidence that the video link is viewable without the owner's signed-in session. The page identifies the upload as December 2, 2026. The observations below were made on December 4, 2026 by pausing and seeking through player controls. Audio and every intervening frame were not reviewed.

| Sample time | Observed visual evidence | Scope / limitation |
| --- | --- | --- |
| 00:04 | QuikTrip ZIP input and initial map | App visible; precise subsequent input gesture not inferred from this frame |
| 00:14 | “Removed from local storage, including ZIP associations and simulated nightly records” and no saved hotels remaining | UI removal feedback; database rows were not directly inspected in this recording sample |
| 00:24 | API results for ZIP 02108, 50 hotels, map, and Add to Local controls | Live-results/source presentation visible |
| 00:34 and 00:44 | Hotel question for October 10–12 under $250 with “Checking saved records” | Chatbot loading state visible |
| 00:54 | Two dated $100 nightly rows, $200 simulated total, expanded evidence panel with model-request metadata | Completed answer and trace presentation; sampled panel portion does not independently establish every proposed-SQL/retrieval field |
| 01:04 | Beacon Hill Hotel and Bistro answer card and $200 stay total while the question is edited toward under $1 | Correct shown checkout-excluded total for the unchanged $100 + $100 course records |
| 01:14 | Under-$1 question loading | Second question is being processed |
| 01:24 | “Insufficient local data” and an explanation that no grounding records were supplied | Honest empty/insufficient-data answer; no invented recommendation shown |
| 01:34 | Original classroom history section and recording controls | The recording is ending; not evidence of a database restart |

[Playback review screenshot at 00:54](../../docs/assignment2-part2/evidence/student-video-review-0054.jpg). The earlier committed live JSON traces and mock rejection tests remain separate, stronger evidence for the complete two-request backend trace and unsafe-query rejection.

The sampled recording does **not establish the manual SQLite value-edit checkpoint**. In particular, it shows a $200 total with $100 nights rather than a verified committed edit to $50/10 rooms and a corresponding $150 total. This does not prove that no edit occurred elsewhere; a timestamp or short supplemental recording showing the database change, committed save, and matching frontend date/value is still needed to mark that checkpoint verified. No student database values were changed during this video review. No Canvas submission has been made.

## Committed rate edit and reread — December 4, 2026

The student reported that a prior attempted edit appeared to revert and then explicitly asked Codex to complete the step. The actual app database still contained 10000 cents and 20 rooms for Beacon Hill Hotel and Bistro on October 10. The existing preservation test passed. Computer control of DB Browser was unavailable, so **Codex performed the authorized edit directly with SQLite**, rather than claiming a student-performed DB Browser action.

A local backup was made outside the repository. Exactly one row was updated in `backend/data/quiktrip.sqlite3`: `nightly_rate_cents=5000`, `rooms_available=10` for the saved Beacon Hill hotel and `stay_date=2026-10-10`. The transaction was committed, the connection closed, and the database reopened to verify persistence. All unrelated rows were compared and remained unchanged. The SQLite database and backup are not published.

The local API returned the changed values. A fresh ZIP 02108 browser search displayed **2026-10-10: $50.00 · 10 rooms**; a full page reload followed by a repeated search displayed the same values. The subsequent live chatbot request returned a grounded October 10–12 stay with **$150 total**, based on October 10 at $50 and October 11 at $100, checkout excluded. The evidence panel contained the updated canonical nights, `query_validated=true`, and two completed model responses. The original December 2 $200 response and the student video remain accurate historical evidence from before this new edit.

[Committed edit verification JSON](../../docs/assignment2-part2/evidence/agent-night-edit-verification.json) · [Refreshed local values](../../docs/assignment2-part2/evidence/committed-night-values.jpg) · [Updated $150 answer](../../docs/assignment2-part2/evidence/edited-rate-answer.jpg) · [Updated live trace](../../docs/assignment2-part2/evidence/edited-rate-live-trace.json)

This establishes the functional stored-value reread and current live behavior. It does not retroactively establish that the student personally completed the separate tutorial's manual checkpoint in DB Browser. No such claim is made. No Canvas upload or submission has been performed.
