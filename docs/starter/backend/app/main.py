"""Hotel browsing and simulated bookings, stored in memory."""

from datetime import date
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, model_validator

app = FastAPI(title="Quik Trip API")

# Placeholder demo travelers; replace with the supplied demo data when available.
TRAVELERS = [{"id": 1, "name": "Alex Morgan"}, {"id": 2, "name": "Jordan Lee"}]
HOTELS = [
    {"id": 1, "name": "Maple House", "city": "Philadelphia", "nightly_rate": 125},
    {"id": 2, "name": "Harbor Inn", "city": "Boston", "nightly_rate": 160},
    {"id": 3, "name": "Parkside Hotel", "city": "Washington", "nightly_rate": 140},
]


class BookingRequest(BaseModel):
    traveler_id: int
    hotel_id: int
    check_in: date
    check_out: date
    guests: int = Field(default=1, ge=1, le=4)

    @model_validator(mode="after")
    def validate_dates(self):
        if self.check_in < date.today():
            raise ValueError("Check-in must be today or later.")
        if self.check_out <= self.check_in:
            raise ValueError("Check-out must be after check-in.")
        return self


class Booking(BookingRequest):
    id: str
    hotel_name: str
    total: int
    status: str = "Simulated confirmation"


bookings: list[Booking] = []


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/travelers")
def list_travelers():
    return TRAVELERS


@app.get("/api/hotels")
def list_hotels():
    return HOTELS


@app.get("/api/bookings", response_model=list[Booking])
def list_bookings(traveler_id: int):
    return [booking for booking in bookings if booking.traveler_id == traveler_id]


@app.post("/api/bookings", response_model=Booking, status_code=201)
def create_booking(request: BookingRequest):
    if not any(traveler["id"] == request.traveler_id for traveler in TRAVELERS):
        raise HTTPException(status_code=404, detail="Demo traveler not found.")
    hotel = next((hotel for hotel in HOTELS if hotel["id"] == request.hotel_id), None)
    if hotel is None:
        raise HTTPException(status_code=404, detail="Hotel not found.")
    booking = Booking(
        **request.model_dump(),
        id=str(uuid4()),
        hotel_name=hotel["name"],
        total=(request.check_out - request.check_in).days * hotel["nightly_rate"],
    )
    bookings.append(booking)
    return booking
