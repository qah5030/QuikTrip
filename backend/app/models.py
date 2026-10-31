"""SQLite relationships, one-time CSV import, and persistent operations."""
import csv
import os
import sqlite3
from contextlib import contextmanager
from datetime import date
from pathlib import Path
from uuid import uuid4

DATA_DIR = Path(__file__).resolve().parents[1] / 'data'
DEFAULT_DB = DATA_DIR / 'quiktrip.sqlite3'


@contextmanager
def connect(path=None):
    db = sqlite3.connect(path or os.environ.get('QUIKTRIP_DB') or DEFAULT_DB, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys = ON')
    try:
        with db:
            yield db
    finally:
        db.close()


def initialize(path=None):
    with connect(path) as db:
        # Serialize startup import, including concurrent server processes.
        db.execute('BEGIN IMMEDIATE')
        statements = [
            'CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL)',
            '''CREATE TABLE IF NOT EXISTS hotels (
                hotel_id TEXT PRIMARY KEY, hotel_name TEXT NOT NULL, city TEXT NOT NULL,
                state TEXT NOT NULL, nightly_rate_usd TEXT NOT NULL)''',
            '''CREATE TABLE IF NOT EXISTS trips (
                trip_id TEXT PRIMARY KEY, hotel_id TEXT NOT NULL REFERENCES hotels(hotel_id),
                trip_name TEXT NOT NULL, check_in TEXT NOT NULL, check_out TEXT NOT NULL)''',
            'CREATE TABLE IF NOT EXISTS users (user_id TEXT PRIMARY KEY, display_name TEXT NOT NULL)',
            '''CREATE TABLE IF NOT EXISTS bookings (
                booking_id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(user_id),
                trip_id TEXT NOT NULL REFERENCES trips(trip_id), booked_on TEXT NOT NULL,
                status TEXT NOT NULL CHECK (status IN ('confirmed', 'cancelled')))''',
        ]
        for statement in statements:
            db.execute(statement)
        if db.execute("SELECT 1 FROM metadata WHERE key = 'seed_v1'").fetchone():
            return
        columns = {
            'hotels': ['hotel_id', 'hotel_name', 'city', 'state', 'nightly_rate_usd'],
            'trips': ['trip_id', 'hotel_id', 'trip_name', 'check_in', 'check_out'],
            'users': ['user_id', 'display_name'],
            'bookings': ['booking_id', 'user_id', 'trip_id', 'booked_on', 'status'],
        }
        for table, fields in columns.items():
            with (DATA_DIR / f'{table}.csv').open(encoding='utf-8-sig', newline='') as source:
                reader = csv.DictReader(source)
                if reader.fieldnames != fields:
                    raise ValueError(f'Unexpected headers in {table}.csv')
                sql = f"INSERT INTO {table} ({', '.join(fields)}) VALUES ({', '.join('?' for _ in fields)})"
                db.executemany(sql, ([row[field] for field in fields] for row in reader))
        db.execute("INSERT INTO metadata VALUES ('seed_v1', 'complete')")


def search_hotels(query, path=None):
    term = query.strip().casefold()
    if not term:
        raise ValueError('Enter a hotel name.')
    with connect(path) as db:
        db.create_function('casefold', 1, str.casefold)
        hotels = [dict(row) for row in db.execute(
            'SELECT * FROM hotels WHERE instr(casefold(hotel_name), ?) > 0 ORDER BY hotel_id', (term,))]
        for hotel in hotels:
            hotel['trips'] = [dict(row) for row in db.execute(
                'SELECT * FROM trips WHERE hotel_id = ? ORDER BY trip_id', (hotel['hotel_id'],))]
        return hotels


def list_users(path=None):
    with connect(path) as db:
        return [dict(row) for row in db.execute('SELECT * FROM users ORDER BY user_id')]


def require(db, table, key, value):
    # Table/key identifiers are internal constants, never request input.
    if not db.execute(f'SELECT 1 FROM {table} WHERE {key} = ?', (value,)).fetchone():
        raise LookupError(f'{key} not found: {value}')


def history(user_id, path=None):
    with connect(path) as db:
        require(db, 'users', 'user_id', user_id)
        return [dict(row) for row in db.execute('''
            SELECT b.*, t.trip_name, t.check_in, t.check_out, h.hotel_name,
                   h.city, h.state, h.nightly_rate_usd
            FROM bookings b JOIN trips t ON b.trip_id = t.trip_id
            JOIN hotels h ON t.hotel_id = h.hotel_id
            WHERE b.user_id = ? ORDER BY b.booked_on DESC, b.booking_id
        ''', (user_id,))]


def create_booking(user_id, trip_id, path=None):
    with connect(path) as db:
        require(db, 'users', 'user_id', user_id)
        require(db, 'trips', 'trip_id', trip_id)
        booking = dict(booking_id='B' + uuid4().hex, user_id=user_id,
                       trip_id=trip_id, booked_on=date.today().isoformat(), status='confirmed')
        db.execute('INSERT INTO bookings VALUES (?, ?, ?, ?, ?)', tuple(booking.values()))
        return booking


def cancel_booking(booking_id, path=None):
    with connect(path) as db:
        require(db, 'bookings', 'booking_id', booking_id)
        db.execute("UPDATE bookings SET status = 'cancelled' WHERE booking_id = ?", (booking_id,))
        return dict(db.execute('SELECT * FROM bookings WHERE booking_id = ?', (booking_id,)).fetchone())


def delete_booking(booking_id, path=None):
    with connect(path) as db:
        require(db, 'bookings', 'booking_id', booking_id)
        db.execute('DELETE FROM bookings WHERE booking_id = ?', (booking_id,))
