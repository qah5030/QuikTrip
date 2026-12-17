"""Location-only classroom activity; leaves the hotel discovery contract unchanged."""
import re
from . import discovery as d


def lookup(zip_code, fetch=d.request_json):
    if not re.fullmatch(r'[0-9]{5}', zip_code):
        raise d.DiscoveryError(400, 'invalid_zip', 'Enter exactly five ZIP-code digits.')
    features = fetch('v1/geocode/search', {'postcode': zip_code, 'type': 'postcode', 'filter': 'countrycode:us', 'limit': 5})
    for feature in features:
        if not isinstance(feature, dict):
            continue
        props = feature.get('properties') or {}
        if not isinstance(props, dict):
            continue
        point = d.coordinates(feature)
        if props.get('postcode') == zip_code and str(props.get('country_code', '')).lower() == 'us' and props.get('result_type') == 'postcode' and point:
            return {'provider': 'Geoapify', 'zip': zip_code, 'location': d.text_field(props.get('formatted')) or zip_code, 'latitude': point[0], 'longitude': point[1]}
    raise d.DiscoveryError(404, 'unresolved_zip', 'No exact U.S. ZIP location was returned.')
