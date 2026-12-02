"""Explicit test-only server. Production app never imports this module.
02108: results; 00000: unresolved; 10001: empty; 99999: rate limit.
"""
import json
from pathlib import Path
import sys
import time
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import discovery
from app.main import app
import uvicorn

fixture = json.loads((Path(__file__).resolve().parents[2] / 'docs/assignment2-part1/fixtures/geoapify.json').read_text())


def fetch(path, params):
    if path == 'v1/geocode/search':
        time.sleep(0.6)
        zip = params['postcode']
        if zip == '99999':
            raise discovery.DiscoveryError(503, 'rate_limited', 'FIXTURE: quota or rate limit reached. Retry later.')
        if zip == '00000':
            return []
        point = json.loads(json.dumps(fixture['geocoding']))
        point[0]['properties']['postcode'] = zip
        point[0]['properties']['formatted'] = f'Fixture ZIP {zip} (not live)'
        fetch.zip = zip
        return point
    return [] if fetch.zip == '10001' else fixture['places']


original = discovery.search
# A single-worker repeatable manual harness, never a production runtime option.
discovery.search = lambda zip: original(zip, fetch)
if __name__ == '__main__':
    print('FIXTURE SERVER ONLY — NO LIVE GEOAPIFY CALLS')
    uvicorn.run(app, host='127.0.0.1', port=8000)
