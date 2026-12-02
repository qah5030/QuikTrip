# Part Two demo and final verification

Use the normal application at http://127.0.0.1:5173, not the mock harness. Keep .env and API keys out of recordings.

1. Search 02108. Show the Saved locally label, a saved hotel, and its October 10–14 simulated nights. Explain that the data is fictional course data and the saved list is a subset.
2. Show Add to Local on API results from a ZIP without saved matches; save a hotel. Repeat the ZIP search and show the stored subset. Remove a newly saved test hotel, preserving any records you want to retain.
3. Refresh and restart the backend/frontend with the same SQLite file. Show that saved data persists. The agent's report separately records automated and browser checks; do not claim your recording shows actions it omits.
4. In DB Browser for SQLite, open backend/data/quiktrip.sqlite3. Record a saved hotel ID and date, edit its nightly_rate_cents and rooms_available, and click Write Changes. Search that ZIP again and show the exact date/value in the frontend. This is the tutorial's student manual checkpoint; an agent's temporary-database test is separate evidence.
5. Ask: Which saved hotels in ZIP 02108 have one room from October 10 to October 12, 2026 under $250 total?
6. Show loading and answer, then expand the evidence panel. Point to the question, proposed SQL, query_validated=true, retrieved rows, canonical grounding records, and TWO live model response IDs (the configured provider is now OpenRouter/Nemotron).
7. Explain that Oct 10–12 means two nights; checkout is excluded. Confirm totals match the nightly records and room count.
8. Ask a no-match/insufficient-data question, such as the same stay under $1 total or dates beyond stored nights. Show the clear result rather than a fabricated recommendation.
9. Use labeled mocks/tests to demonstrate rejected SQL and quota/offline failure handling; do not intentionally exhaust the provider. The fixed evidence file records that the malicious proposal could not change the database.
10. Upload a new Part Two video to Kaltura, set the appropriate unlisted visibility, and supply its link. The Part One video does not demonstrate the new chatbot.

The final report must include the assessed commit, this new video link, research, early mockup, exact expected/observed checks, and an AI disclosure. Review report limitations before submitting it to the separate Part Two Canvas assignment.
