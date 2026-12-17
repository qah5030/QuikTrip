# Public API Integration — activity report

The existing Vue/FastAPI travel app now has a location-only ZIP input, a fixed “Look up ZIP 16802” milestone button, and a table containing the entered ZIP, returned location, latitude, longitude, and provider. The backend health endpoint reports `geoapify_configured: true`; no key is sent to Vue or displayed.

Agent-operated live checks on December 16, 2026:

| Check | Expected | Observed |
| --- | --- | --- |
| Backend `/api/health` | Key presence only | HTTP 200; configured true, no key value |
| Backend `/api/zip-location?zip=16802` | Real Geoapify location | HTTP 200: State College, PA 16802; 40.803167822, -77.861384958 |
| Fixed ZIP button | Request 16802 through FastAPI | Browser displayed returned location table |
| Entered ZIP 02108 | Preserve leading zero; use entered ZIP | Table displayed Beacon Hill, Boston, MA 02108; 42.357585237, -71.06593173 |
| Invalid ZIP / no exact match | Reject or report unresolved | Three mocked adapter tests cover validation, exact U.S. matching and no results |

The initial live call failed on local certificate configuration. Restarting with `SSL_CERT_FILE=/etc/ssl/cert.pem` used the system CA bundle without disabling TLS validation; the repeated live request and both browser tests succeeded. Credentials remain in ignored `backend/.env`.

Evidence: [16802 browser table](https://github.com/qah5030/QuikTrip/blob/assignment2_part2_in_class/docs/class-activities/zip16802.png), [entered ZIP table](https://github.com/qah5030/QuikTrip/blob/assignment2_part2_in_class/docs/class-activities/zip02108.png), [health](https://github.com/qah5030/QuikTrip/blob/assignment2_part2_in_class/docs/class-activities/health.json), [real backend response](https://github.com/qah5030/QuikTrip/blob/assignment2_part2_in_class/docs/class-activities/zip16802.json). The cumulative suite passed 42 backend tests and the production build. Automated mocks are separate from the live browser observations above. All changes and observations were agent-assisted; no in-class TA demonstration is claimed.
