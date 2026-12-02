"""External-place model and Geoapify adapter; independent of sample booking tables."""
import json
import math
import os
from pathlib import Path
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

RADIUS = 5000
LIMIT = 50


class DiscoveryError(Exception):
    def __init__(self, status, code, message):
        self.status, self.code, self.message = status, code, message
        super().__init__(message)


def api_key():
    # Only read this one setting; never expose keys or upstream URLs in errors.
    value = os.environ.get('GEOAPIFY_API_KEY', '').strip()
    if not value:
        path = Path(__file__).resolve().parents[1] / '.env'
        if path.exists():
            for line in path.read_text().splitlines():
                name, sep, candidate = line.strip().partition('=')
                if sep and name.strip() == 'GEOAPIFY_API_KEY':
                    value = candidate.strip().strip('\"\'')
    if not value or value == 'your_geoapify_key_here':
        raise DiscoveryError(503, 'not_configured', 'Live search is not configured. Add GEOAPIFY_API_KEY to backend/.env and restart the backend.')
    return value


def request_json(path, params):
    url = 'https://api.geoapify.com/' + path + '?' + urlencode({**params, 'apiKey': api_key()})
    try:
        with urlopen(Request(url, headers={'Accept': 'application/json'}), timeout=12) as response:
            data = json.load(response)
    except HTTPError as error:
        if error.code == 429:
            raise DiscoveryError(503, 'rate_limited', 'The location service quota or rate limit was reached. Please retry later.') from None
        raise DiscoveryError(502, 'provider_error', 'The location service could not complete this request. Please retry later.') from None
    except (URLError, TimeoutError, OSError):
        raise DiscoveryError(502, 'provider_unavailable', 'The location service could not be reached. Please retry.') from None
    except (ValueError, UnicodeError):
        raise DiscoveryError(502, 'invalid_response', 'The location service returned an invalid response. Please retry.') from None
    if not isinstance(data, dict) or not isinstance(data.get('features'), list):
        raise DiscoveryError(502, 'invalid_response', 'The location service returned an invalid response. Please retry.')
    return data['features']


def text_field(value):
    return value.strip() if isinstance(value, str) and value.strip() else None


def coordinates(feature):
    point = feature.get('geometry') or {}
    if not isinstance(point, dict):
        return None
    xy = point.get('coordinates')
    if point.get('type') != 'Point' or not isinstance(xy, list) or len(xy) != 2:
        return None
    lon, lat = xy
    if any(isinstance(n, bool) or not isinstance(n, (int, float)) or not math.isfinite(n) for n in xy):
        return None
    return (lat, lon) if -90 <= lat <= 90 and -180 <= lon <= 180 else None


def distance_m(a, b):
    lat1, lat2 = math.radians(a[0]), math.radians(b[0])
    dlat, dlon = lat2 - lat1, math.radians(b[1] - a[1])
    h = math.sin(dlat / 2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2)**2
    return 6371000 * 2 * math.asin(min(1, math.sqrt(h)))


def search(zip_code, fetch=request_json):
    if not re.fullmatch(r'[0-9]{5}', zip_code):
        raise DiscoveryError(400, 'invalid_zip', 'Enter exactly five ZIP-code digits, including any leading zeros.')
    locations = fetch('v1/geocode/search', {
        'postcode': zip_code, 'type': 'postcode', 'filter': 'countrycode:us', 'limit': 5,
    })
    center = None
    for feature in locations:
        if not isinstance(feature, dict):
            raise DiscoveryError(502, 'invalid_response', 'The location service returned invalid location data.')
        props = feature.get('properties') or {}
        if not isinstance(props, dict):
            raise DiscoveryError(502, 'invalid_response', 'The location service returned invalid location data.')
        if (props.get('postcode') == zip_code and str(props.get('country_code', '')).lower() == 'us'
                and props.get('result_type') == 'postcode' and coordinates(feature)):
            lat, lon = coordinates(feature)
            center = {'zip': zip_code, 'latitude': lat, 'longitude': lon,
                      'label': text_field(props.get('formatted')) or f'U.S. ZIP {zip_code}'}
            break
    if center is None:
        raise DiscoveryError(404, 'unresolved_zip', f'The service could not establish U.S. ZIP {zip_code}. Try another ZIP code.')
    lat, lon = center['latitude'], center['longitude']
    features = fetch('v2/places', {
        'categories': 'accommodation.hotel', 'filter': f'circle:{lon},{lat},{RADIUS}',
        'bias': f'proximity:{lon},{lat}', 'limit': LIMIT,
    })
    hotels, seen, omitted = [], set(), 0
    for feature in features:
        if not isinstance(feature, dict):
            raise DiscoveryError(502, 'invalid_response', 'The location service returned invalid hotel data.')
        p, xy = feature.get('properties') or {}, coordinates(feature)
        if not isinstance(p, dict):
            raise DiscoveryError(502, 'invalid_response', 'The location service returned invalid hotel data.')
        place_id = p.get('place_id')
        if not isinstance(place_id, str) or not place_id or not xy:
            omitted += 1
            continue
        distance = distance_m((lat, lon), xy)
        if distance > RADIUS:
            omitted += 1
            continue
        if place_id in seen:
            continue
        seen.add(place_id)
        hotels.append({'place_id': place_id, 'name': text_field(p.get('name')) or 'Hotel name unavailable',
                       'address': text_field(p.get('formatted')), 'latitude': xy[0], 'longitude': xy[1],
                       'distance_m': round(distance)})
    return {'provider': 'Geoapify', 'center': center, 'radius_m': RADIUS, 'limit': LIMIT,
            'limit_reached': len(features) >= LIMIT, 'omitted_count': omitted,
            'hotels': sorted(hotels, key=lambda h: h['distance_m'])}
