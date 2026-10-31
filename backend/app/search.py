"""Reconstructed Part 1: search supplied CSV hotel names and join stays."""
import csv
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[1] / 'data'


def read_csv(name):
    with (DATA_DIR / name).open(encoding='utf-8-sig', newline='') as source:
        return list(csv.DictReader(source))


def search_hotels(query):
    term = query.strip().casefold()
    if not term:
        raise ValueError('Enter a hotel name.')
    hotels = [hotel for hotel in read_csv('hotels.csv')
              if term in hotel['hotel_name'].casefold()]
    trips = read_csv('trips.csv')
    return [dict(hotel, trips=[trip for trip in trips
                              if trip['hotel_id'] == hotel['hotel_id']])
            for hotel in hotels]
