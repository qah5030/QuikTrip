"""Disk-backed persistence tests; never modify the application database."""
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from app import models


class PersistenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / 'test.sqlite3'
        models.initialize(self.path)

    def tearDown(self):
        self.temp.cleanup()

    def test_seed_matches_csvs(self):
        import csv
        with models.connect(self.path) as db:
            for table in ['hotels', 'trips', 'users', 'bookings']:
                with (models.DATA_DIR / f'{table}.csv').open(encoding='utf-8-sig') as source:
                    expected = list(csv.DictReader(source))
                self.assertEqual([dict(row) for row in db.execute(f'SELECT * FROM {table}')], expected)
            self.assertEqual(list(db.execute('PRAGMA foreign_key_check')), [])

    def test_crud_and_process_restart(self):
        self.assertEqual(models.history('U006', self.path), [])
        created = models.create_booking('U006', 'T001', self.path)
        booking_id = created['booking_id']
        self.assertEqual(models.history('U006', self.path)[0]['booking_id'], booking_id)
        models.cancel_booking(booking_id, self.path)
        models.cancel_booking('B001', self.path)
        models.delete_booking('B002', self.path)
        # New Python process opens the same file and runs startup seeding.
        subprocess.run([sys.executable, '-c', 'from app.models import initialize; import sys; initialize(sys.argv[1])', str(self.path)], check=True)
        self.assertEqual(models.history('U006', self.path)[0]['status'], 'cancelled')
        history = models.history('U001', self.path)
        self.assertEqual([row['booking_id'] for row in history], ['B001'])
        self.assertEqual(history[0]['status'], 'cancelled')
        models.delete_booking(booking_id, self.path)
        models.initialize(self.path)
        self.assertEqual(models.history('U006', self.path), [])
        with models.connect(self.path) as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM bookings').fetchone()[0], 5)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM hotels').fetchone()[0], 8)

    def test_growth_beyond_seed_count(self):
        ids = {models.create_booking('U006', 'T001', self.path)['booking_id'] for _ in range(15)}
        self.assertEqual(len(ids), 15)
        self.assertEqual(len(models.history('U006', self.path)), 15)
        models.initialize(self.path)
        self.assertEqual(len(models.history('U006', self.path)), 15)

    def test_records_added_after_seeding(self):
        # Copy supplied values with new IDs only in this disposable test database.
        with models.connect(self.path) as db:
            db.execute("INSERT INTO users SELECT 'U-added', display_name FROM users WHERE user_id = 'U006'")
            db.execute("INSERT INTO hotels SELECT 'H-added', hotel_name, city, state, nightly_rate_usd FROM hotels WHERE hotel_id = 'H001'")
            db.execute("INSERT INTO trips SELECT 'T-added', 'H-added', trip_name, check_in, check_out FROM trips WHERE trip_id = 'T001'")
        booking = models.create_booking('U-added', 'T-added', self.path)
        self.assertIn('U-added', [user['user_id'] for user in models.list_users(self.path)])
        self.assertIn('H-added', [hotel['hotel_id'] for hotel in models.search_hotels('Harbor', self.path)])
        models.cancel_booking(booking['booking_id'], self.path)
        models.initialize(self.path)
        self.assertEqual(models.history('U-added', self.path)[0]['status'], 'cancelled')
        models.delete_booking(booking['booking_id'], self.path)
        self.assertEqual(models.history('U-added', self.path), [])

    def test_references_and_missing_records(self):
        for user, trip in [('missing', 'T001'), ('U001', 'missing')]:
            with self.assertRaises(LookupError):
                models.create_booking(user, trip, self.path)
        with self.assertRaises(LookupError):
            models.history('missing', self.path)
        for action in [models.cancel_booking, models.delete_booking]:
            with self.assertRaises(LookupError):
                action('missing', self.path)
        with self.assertRaises(sqlite3.IntegrityError):
            with models.connect(self.path) as db:
                db.execute("INSERT INTO bookings VALUES ('invalid', 'missing', 'T001', '2026-10-31', 'confirmed')")

    def test_failed_seed_rolls_back(self):
        from unittest.mock import patch
        empty = Path(self.temp.name) / 'missing-data'
        empty.mkdir()
        path = Path(self.temp.name) / 'failed.sqlite3'
        with patch.object(models, 'DATA_DIR', empty):
            with self.assertRaises(FileNotFoundError):
                models.initialize(path)
        models.initialize(path)
        self.assertEqual(len(models.list_users(path)), 6)
