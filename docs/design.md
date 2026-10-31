# Reconstructed Part 1 design

This is a later reconstruction, not an original checkpoint. Vue displays a plain search form and hotel/stay table. FastAPI exposes GET /api/hotels/search. Python search.py reads hotels.csv and trips.csv, filters hotel_name, and joins through hotel_id. It preserves supplied values and text IDs. There is no SQLite persistence or booking CRUD. Main retains those Part 2 features separately.
