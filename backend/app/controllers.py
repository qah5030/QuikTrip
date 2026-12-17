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
    from . import discovery as places
    try:
        places.api_key()
        configured = True
    except places.DiscoveryError:
        configured = False
    return {'status': 'ok', 'geoapify_configured': configured}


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


# Part Two has separate contracts; the published Part One discovery API stays frozen.
class SavedHotel(BaseModel):
    place_id: str = Field(min_length=1, max_length=1000)
    name: str | None = Field(default=None, max_length=500)
    address: str | None = Field(default=None, max_length=2000)
    latitude: float = Field(ge=-90, le=90, allow_inf_nan=False)
    longitude: float = Field(ge=-180, le=180, allow_inf_nan=False)


class ZipCenter(BaseModel):
    zip: str = Field(pattern=r'^[0-9]{5}$')
    label: str = Field(min_length=1, max_length=2000)
    latitude: float = Field(ge=-90, le=90, allow_inf_nan=False)
    longitude: float = Field(ge=-180, le=180, allow_inf_nan=False)


class SaveLocal(BaseModel):
    hotel: SavedHotel
    center: ZipCenter


@router.get('/local/status')
def local_status():
    from . import local_hotels
    return {'saved_ids': local_hotels.saved_ids()}


@router.get('/local/search')
def local_search(zip: str = ''):
    from . import local_hotels
    try:
        return local_hotels.search(zip)
    except ValueError as error:
        raise HTTPException(400, str(error)) from None


@router.post('/local/hotels')
def save_local(request: SaveLocal):
    from . import local_hotels
    try:
        return local_hotels.save(request.hotel.model_dump(), request.center.model_dump())
    except ValueError as error:
        raise HTTPException(400, str(error)) from None


@router.delete('/local/hotels/{hotel_id:path}', status_code=204)
def remove_local(hotel_id: str):
    from . import local_hotels
    local_hotels.remove(hotel_id)
    return Response(status_code=204)


class ChatQuestion(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


@router.post('/chat')
def hotel_chat(request: ChatQuestion):
    from . import chatbot
    try:
        return chatbot.ask(request.question)
    except chatbot.ChatError as error:
        raise HTTPException(error.status, {'code': error.code, 'message': error.message, 'trace': error.trace}) from None


@router.get('/chat/config')
def chat_config():
    from . import chatbot
    try:
        return chatbot.provider_config()
    except chatbot.ChatError as error:
        raise HTTPException(error.status, {'code': error.code, 'message': error.message}) from None


@router.get('/zip-location')
def zip_location(zip: str = ''):
    from . import zip_lookup, discovery as places
    try:
        return zip_lookup.lookup(zip)
    except places.DiscoveryError as error:
        raise HTTPException(error.status, {'code': error.code, 'message': error.message}) from None
