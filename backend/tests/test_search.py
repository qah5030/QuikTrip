"""Verify joins and search behavior against the unchanged instructor data."""
import unittest
from app.search import search_hotels


class SearchTests(unittest.TestCase):
    def test_supplied_searches(self):
        for term, hotel_id, expected in [
            ('Harbor Lantern Hotel', 'H001', ['T001', 'T009']),
            ('Maple Square Inn', 'H002', ['T002', 'T010']),
        ]:
            with self.subTest(term=term):
                hotels = search_hotels(term)
                self.assertEqual([hotel['hotel_id'] for hotel in hotels], [hotel_id])
                self.assertEqual([trip['trip_id'] for trip in hotels[0]['trips']], expected)
                self.assertTrue(all(trip['hotel_id'] == hotel_id for trip in hotels[0]['trips']))

    def test_no_match(self):
        self.assertEqual(search_hotels('NoSuchHotelXYZ'), [])

    def test_partial_case_insensitive_and_trimmed(self):
        self.assertEqual(search_hotels('  hArBoR lAnTeRn  '), search_hotels('Harbor Lantern Hotel'))

    def test_blank(self):
        with self.assertRaisesRegex(ValueError, 'Enter a hotel name'):
            search_hotels('   ')


if __name__ == '__main__':
    unittest.main()
