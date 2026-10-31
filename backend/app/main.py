"""QuikTrip reconstructed Part 1 JSON search API."""
import csv
import logging
from fastapi import FastAPI, HTTPException
from .search import search_hotels

app = FastAPI(title='QuikTrip API — reconstructed Part 1')


@app.get('/api/health')
def health():
    return {'status': 'ok'}


@app.get('/api/hotels/search')
def hotel_search(q: str = ''):
    try:
        return {'query': q.strip(), 'hotels': search_hotels(q)}
    except ValueError as error:
        raise HTTPException(400, str(error)) from error
    except (OSError, KeyError, csv.Error, UnicodeError) as error:
        logging.getLogger(__name__).exception('Could not read supplied CSVs')
        raise HTTPException(500, 'Hotel data is unavailable.') from error
