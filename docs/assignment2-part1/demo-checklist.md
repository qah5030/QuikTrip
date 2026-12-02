# Live verification and recording still required

1. Configure your own Geoapify key in backend/.env. Keep that file and the key out of the recording and Git.
2. Stop any fixture backend. Start the normal FastAPI entry point from README plus Vite.
3. Record the actual observation date and ZIP (suggested 02108 to exercise a leading zero, then a ZIP relevant to you). Do not expect a fixed count.
4. In the browser, show ZIP input, loading, resolved label, returned hotels, and matching map markers. Confirm the returned postcode is exactly the entered ZIP and country is U.S.
5. Select one list entry; show the matching popup and selected marker. Select another marker by mouse, then by keyboard Enter/Space; show the same selected list entry.
6. Show blank or short invalid input and its specific message. Use the labeled fixture harness separately for repeatable unresolved, empty, rate-limit, and missing-field cases; announce that those are synthetic.
7. Check a narrow browser window manually; confirm list stacks above map, controls remain usable, and attribution stays visible. The automated resize attempt in this session did not actually resize the page.
8. Save the screen recording to a location accessible to the instructor. Do not substitute screenshots or the earlier Assignment 1 videos for this new live demo.
9. Add video URL, live expected/observed results, observation date, and exact assessed commit to report.md. Commit/publish the changes and verify instructor access to all linked artifacts before upload.

Suggested narration: “This is Assignment 2 Part One. Geoapify resolves this exact U.S. ZIP, then the backend searches within 5 km of that returned point. The list and numbered map markers show the same provider places. Missing fields stay unavailable; this feature does not provide prices, ratings, availability, or bookings.”
