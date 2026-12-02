"""Persistent API hotel snapshots and simulated course nights; additive schema only."""
from datetime import date, timedelta
import re
from . import models, discovery

DEMO_START = date(2026, 10, 10)
DEMO_DATES = [(DEMO_START + timedelta(days=i)).isoformat() for i in range(5)]


def initialize(path=None):
    with models.connect(path) as db:
        db.executescript('''
        CREATE TABLE IF NOT EXISTS saved_hotels (
            hotel_id TEXT PRIMARY KEY, name TEXT, address TEXT,
            latitude REAL NOT NULL CHECK(latitude BETWEEN -90 AND 90),
            longitude REAL NOT NULL CHECK(longitude BETWEEN -180 AND 180));
        CREATE TABLE IF NOT EXISTS saved_zip_context (
            zip TEXT PRIMARY KEY, label TEXT NOT NULL,
            latitude REAL NOT NULL CHECK(latitude BETWEEN -90 AND 90),
            longitude REAL NOT NULL CHECK(longitude BETWEEN -180 AND 180));
        CREATE TABLE IF NOT EXISTS saved_hotel_zips (
            hotel_id TEXT NOT NULL REFERENCES saved_hotels(hotel_id) ON DELETE CASCADE,
            zip TEXT NOT NULL REFERENCES saved_zip_context(zip) ON DELETE CASCADE,
            PRIMARY KEY(hotel_id, zip));
        CREATE TABLE IF NOT EXISTS demo_hotel_nights (
            hotel_id TEXT NOT NULL REFERENCES saved_hotels(hotel_id) ON DELETE CASCADE,
            stay_date TEXT NOT NULL CHECK(length(stay_date)=10 AND date(stay_date)=stay_date),
            nightly_rate_cents INTEGER NOT NULL DEFAULT 10000
                CHECK(typeof(nightly_rate_cents)='integer' AND nightly_rate_cents >= 0),
            rooms_available INTEGER NOT NULL DEFAULT 20
                CHECK(typeof(rooms_available)='integer' AND rooms_available >= 0),
            PRIMARY KEY(hotel_id,stay_date));
        ''')


def validate_zip(zip):
    if not re.fullmatch(r'[0-9]{5}', zip):
        raise ValueError('Enter exactly five ZIP-code digits.')


def saved_ids(path=None):
    with models.connect(path) as db:
        return [r[0] for r in db.execute('SELECT hotel_id FROM saved_hotels ORDER BY hotel_id')]


def save(hotel, center, path=None):
    validate_zip(center['zip'])
    with models.connect(path) as db:
        db.execute('BEGIN IMMEDIATE')
        existing = db.execute('SELECT * FROM saved_zip_context WHERE zip=?', (center['zip'],)).fetchone()
        lat, lon = (existing['latitude'], existing['longitude']) if existing else (center['latitude'], center['longitude'])
        if discovery.distance_m((lat, lon), (hotel['latitude'], hotel['longitude'])) > discovery.RADIUS:
            raise ValueError('Hotel must be within 5 km of the stored ZIP search point.')
        db.execute('INSERT OR IGNORE INTO saved_hotels VALUES (?,?,?,?,?)', (
            hotel['place_id'], None if hotel.get('name') == 'Hotel name unavailable' else hotel.get('name'),
            hotel.get('address'), hotel['latitude'], hotel['longitude']))
        db.execute('INSERT OR IGNORE INTO saved_zip_context VALUES (?,?,?,?)', (
            center['zip'], center['label'], center['latitude'], center['longitude']))
        db.execute('INSERT OR IGNORE INTO saved_hotel_zips VALUES (?,?)', (hotel['place_id'], center['zip']))
        db.executemany('INSERT OR IGNORE INTO demo_hotel_nights(hotel_id,stay_date) VALUES (?,?)',
                       [(hotel['place_id'], day) for day in DEMO_DATES])
    return {'place_id': hotel['place_id'], 'saved': True, 'simulated_course_data': True}


def remove(hotel_id, path=None):
    with models.connect(path) as db:
        db.execute('DELETE FROM saved_hotels WHERE hotel_id=?', (hotel_id,))
        db.execute('DELETE FROM saved_zip_context WHERE zip NOT IN (SELECT zip FROM saved_hotel_zips)')


def search(zip, path=None):
    validate_zip(zip)
    with models.connect(path) as db:
        center = db.execute('SELECT * FROM saved_zip_context WHERE zip=?', (zip,)).fetchone()
        rows = db.execute('''SELECT h.* FROM saved_hotels h JOIN saved_hotel_zips z
                             ON h.hotel_id=z.hotel_id WHERE z.zip=? ORDER BY h.hotel_id''', (zip,)).fetchall()
        hotels = []
        for row in rows:
            h = dict(row)
            hotels.append({'place_id': h['hotel_id'], 'name': h['name'] or 'Hotel name unavailable',
                           'address': h['address'], 'latitude': h['latitude'], 'longitude': h['longitude'],
                           'distance_m': round(discovery.distance_m((center['latitude'], center['longitude']),
                                                                   (h['latitude'], h['longitude']))),
                           'saved': True, 'nights': [dict(r) for r in db.execute(
                               'SELECT stay_date,nightly_rate_cents,rooms_available FROM demo_hotel_nights WHERE hotel_id=? ORDER BY stay_date',
                               (h['hotel_id'],))]})
    return {'provider': 'Geoapify (saved snapshots)', 'source': 'local', 'center': dict(center) if center else None,
            'radius_m': 5000, 'limit': None, 'limit_reached': False, 'omitted_count': 0,
            'simulated_course_data': True, 'hotels': hotels}
