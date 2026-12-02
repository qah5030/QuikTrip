"""JSON API controllers: validate requests and delegate persistence to models."""
from typing import Literal
from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, Field
from . import models

router = APIRouter(prefix='/api')


class BookingCreate(BaseModel):
    user_id: str = Field(min_length=1)
    trip_id: str = Field(min_length=1)


class BookingUpdate(BaseModel):
    status: Literal['cancelled']


@router.get('/health')
def health():
    return {'status': 'ok'}


@router.get('/hotels/search')
def hotel_search(q: str = ''):
    try:
        return {'query': q.strip(), 'hotels': models.search_hotels(q)}
    except ValueError as error:
        raise HTTPException(400, str(error)) from error


@router.get('/users')
def users():
    return models.list_users()


@router.get('/bookings')
def bookings(user_id: str):
    return models.history(user_id)


@router.post('/bookings', status_code=201)
def create(request: BookingCreate):
    return models.create_booking(request.user_id, request.trip_id)


@router.patch('/bookings/{booking_id}')
def update(booking_id: str, request: BookingUpdate):
    return models.cancel_booking(booking_id)


@router.delete('/bookings/{booking_id}', status_code=204)
def delete(booking_id: str):
    models.delete_booking(booking_id)
    return Response(status_code=204)


@router.get('/discovery')
def discovery(zip: str = ''):
    from . import discovery as places
    try:
        return places.search(zip)
    except places.DiscoveryError as error:
        raise HTTPException(error.status, {'code': error.code, 'message': error.message}) from None
