"""Labeled mocks: no live requests or quota consumed."""
import io
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from app import discovery as d


def feature(p, lon=-71.06, lat=42.36):
    return {'properties': p, 'geometry': {'type': 'Point', 'coordinates': [lon, lat]}}


def center(zip='02108', country='us', kind='postcode'):
    return feature({'postcode': zip, 'country_code': country, 'result_type': kind, 'formatted': 'Fixture ZIP 02108'})


class SearchTests(unittest.TestCase):
    def search(self, locations=None, hotels=None, zip='02108'):
        self.calls = []
        def fetch(path, params):
            self.calls.append((path, params))
            return ([center()] if locations is None else locations) if len(self.calls) == 1 else (hotels or [])
        return d.search(zip, fetch)

    def test_leading_zero_and_exact_request(self):
        result = self.search(hotels=[feature({'place_id': 'fixture-1', 'name': 'Fixture hotel'})])
        self.assertEqual(result['center']['zip'], '02108')
        self.assertEqual(self.calls[0][1]['filter'], 'countrycode:us')
        self.assertEqual(self.calls[0][1]['type'], 'postcode')
        self.assertEqual(self.calls[1][1]['filter'], 'circle:-71.06,42.36,5000')
        self.assertEqual(self.calls[1][1]['categories'], 'accommodation.hotel')
        self.assertEqual(result['hotels'][0]['name'], 'Fixture hotel')

    def test_invalid_input_never_calls_provider(self):
        for zip in ['', '2108', '021080', 'abcde', '１２３４５', ' 02108']:
            with self.subTest(zip=zip), self.assertRaises(d.DiscoveryError) as error:
                self.search(zip=zip)
            self.assertEqual(error.exception.code, 'invalid_zip')
            self.assertEqual(self.calls, [])

    def test_mismatched_country_zip_or_type_never_queries_places(self):
        for location in [center('10001'), center(country='ca'), center(kind='city')]:
            with self.assertRaises(d.DiscoveryError) as error:
                self.search(locations=[location])
            self.assertEqual(error.exception.code, 'unresolved_zip')
            self.assertEqual(len(self.calls), 1)

    def test_unresolved_and_successfully_empty_are_distinct(self):
        with self.assertRaises(d.DiscoveryError):
            self.search(locations=[])
        self.assertEqual(self.search()['hotels'], [])

    def test_missing_fields_dedup_and_unusable_points(self):
        hotels = [feature({'place_id': 'a'}), feature({'place_id': 'a'}),
                  feature({'place_id': 'far'}, lon=-73), feature({}),
                  feature({'place_id': 'bad'}, lat=float('nan'))]
        result = self.search(hotels=hotels)
        self.assertEqual(len(result['hotels']), 1)
        self.assertEqual(result['hotels'][0]['name'], 'Hotel name unavailable')
        self.assertIsNone(result['hotels'][0]['address'])
        self.assertEqual(result['omitted_count'], 3)

    @patch.object(d, 'api_key', return_value='fake-key-only-for-unit-test')
    def test_provider_failures_are_never_empty_successes(self, key):
        failures = [(HTTPError('url', 429, 'limit', {}, None), 'rate_limited'),
                    (HTTPError('url', 403, 'forbidden', {}, None), 'provider_error'),
                    (HTTPError('url', 500, 'failure', {}, None), 'provider_error'),
                    (URLError('offline'), 'provider_unavailable'),
                    (TimeoutError(), 'provider_unavailable')]
        for failure, code in failures:
            with patch.object(d, 'urlopen', side_effect=failure), self.assertRaises(d.DiscoveryError) as error:
                d.request_json('v2/places', {})
            self.assertEqual(error.exception.code, code)
            self.assertNotIn('fake-key', str(error.exception))

    @patch.object(d, 'api_key', return_value='fake-test-key')
    def test_malformed_payload_is_failure(self, key):
        for payload in [b'invalid', b'{"error":"bad"}', b'[]']:
            with patch.object(d, 'urlopen', return_value=io.BytesIO(payload)), self.assertRaises(d.DiscoveryError) as error:
                d.request_json('v2/places', {})
            self.assertEqual(error.exception.code, 'invalid_response')

    def test_invalid_feature_properties_fail_clearly(self):
        for locations, hotels in [([{'properties': 'broken'}], []),
                                   (None, [{'properties': ['broken']}])]:
            with self.assertRaises(d.DiscoveryError) as error:
                self.search(locations=locations, hotels=hotels)
            self.assertEqual(error.exception.code, 'invalid_response')

    def test_limit_disclosure(self):
        result = self.search(hotels=[feature({'place_id': str(i)}) for i in range(50)])
        self.assertTrue(result['limit_reached'])
        self.assertEqual(result['limit'], 50)


class ControllerTests(unittest.TestCase):
    def test_controller_contract(self):
        from fastapi import HTTPException
        from app.controllers import discovery
        with self.assertRaises(HTTPException) as error:
            discovery('1234')
        self.assertEqual(error.exception.status_code, 400)
        self.assertEqual(error.exception.detail['code'], 'invalid_zip')
        with patch.object(d, 'search', side_effect=d.DiscoveryError(503, 'rate_limited', 'Retry later.')):
            with self.assertRaises(HTTPException) as error:
                discovery('02108')
        self.assertEqual(error.exception.status_code, 503)
        self.assertEqual(error.exception.detail['code'], 'rate_limited')
