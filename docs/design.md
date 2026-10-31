# QuikTrip Part 2 design

## MVC mapping

Models (`backend/app/models.py`) define hotels, trips, users, and bookings and own SQLite reads/writes. Controllers (`backend/app/controllers.py`) define JSON API routes and validate request bodies. The Vue view (`frontend/src/App.vue`) gathers input, requests operations, and displays results/errors. It does not filter hotel data or access SQL. `main.py` initializes storage at FastAPI lifespan startup and maps shared errors.

## Relationships and persistence

`trips.hotel_id` references `hotels.hotel_id`; `bookings.user_id` references `users.user_id`; `bookings.trip_id` references `trips.trip_id`. Supplied IDs, dates, and values are preserved. Rates remain text to preserve source representation. Each connection enables foreign keys. SQL values use parameters.

Startup takes an immediate transaction lock, creates the schema, and checks `metadata.seed_v1`. Only an unseeded database imports all four CSVs. Import and marker commit atomically; failures roll back. A marker, rather than row counts, prevents deleted records from being restored. Concurrent initializers serialize. No application maximum derives from seed counts. New bookings receive UUID-based IDs, and database primary keys enforce uniqueness. Existing seed IDs never change. Every operation closes its connection after commit or rollback.

## Decisions and limitations

The pack defines confirmed/cancelled statuses but no capacity or duplicate-booking prohibition; duplicates are allowed. Cancellation changes status without deleting history; deletion removes the selected row. PATCH supports cancellation only. Supplied past dates remain selectable for classroom simulations. New booked-on dates use server local date. No hotel/user/trip administration interface, authentication, real inventory, payments, surge pricing, schema migrations, or pagination is added. IDs are not authorization credentials.

The browser reloads history after writes and offers error/empty/loading states. Deletion asks for confirmation. After page refresh the traveler selection defaults to the first user; reselect the traveler to verify persisted history. Search strings and UI selection are not persisted. The SQLite file, not frontend state, stores bookings. Production deployment would need API routing and a writable persistent database path.
