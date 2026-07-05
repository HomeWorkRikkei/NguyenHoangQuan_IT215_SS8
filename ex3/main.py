from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import date
from enum import Enum

app = FastAPI(title="Co-working Space Booking API")

class DeskStatus(str, Enum):
    AVAILABLE = "AVAILABLE"
    UNAVAILABLE = "UNAVAILABLE"
    MAINTENANCE = "MAINTENANCE"

class BookingStatus(str, Enum):
    PENDING = "PENDING"
    PAID = "PAID"
    CANCELLED = "CANCELLED"

class Desk(BaseModel):
    id: int
    desk_number: str
    zone: str
    price_per_day: float = Field(..., gt=0)
    status: DeskStatus

class DeskCreate(BaseModel):
    desk_number: str
    zone: str
    price_per_day: float = Field(..., gt=0)
    status: DeskStatus

class Booking(BaseModel):
    id: int
    desk_id: int
    customer_name: str
    booking_date: date
    payment_status: BookingStatus

class BookingCreate(BaseModel):
    desk_id: int
    customer_name: str
    booking_date: date
    payment_status: BookingStatus

desks: List[Desk] = [
    Desk(id=1, desk_number="DSK-A-01", zone="Zone A - Quiet Space", price_per_day=150000.0, status=DeskStatus.AVAILABLE),
    Desk(id=2, desk_number="DSK-B-02", zone="Zone B - Creative", price_per_day=200000.0, status=DeskStatus.AVAILABLE),
    Desk(id=3, desk_number="DSK-C-03", zone="Zone C - Panoramic", price_per_day=250000.0, status=DeskStatus.MAINTENANCE)
]

bookings: List[Booking] = [
    Booking(id=1, desk_id=1, customer_name="Nguyen Van A", booking_date=date(2026, 7, 1), payment_status=BookingStatus.PAID)
]

@app.post("/desks", response_model=Desk, status_code=201)
def create_desk(desk_in: DeskCreate):
    if any(d.desk_number.upper() == desk_in.desk_number.upper() for d in desks):
        raise HTTPException(status_code=400, detail="Desk number must be unique")
    new_id = max([d.id for d in desks], default=0) + 1
    new_desk = Desk(id=new_id, **desk_in.model_dump())
    desks.append(new_desk)
    return new_desk

@app.get("/desks", response_model=List[Desk])
def get_desks(
    zone_keyword: Optional[str] = Query(None),
    max_price: Optional[float] = Query(None),
    status: Optional[DeskStatus] = Query(None)
):
    result = desks
    if zone_keyword:
        result = [d for d in result if zone_keyword.lower() in d.zone.lower()]
    if max_price is not None:
        result = [d for d in result if d.price_per_day <= max_price]
    if status:
        result = [d for d in result if d.status == status]
    return result

@app.get("/desks/{desk_id}", response_model=Desk)
def get_desk(desk_id: int):
    for d in desks:
        if d.id == desk_id:
            return d
    raise HTTPException(status_code=404, detail="Desk not found")

@app.put("/desks/{desk_id}", response_model=Desk)
def update_desk(desk_id: int, desk_in: DeskCreate):
    for i, d in enumerate(desks):
        if d.id == desk_id:
            if any(exist_d.desk_number.upper() == desk_in.desk_number.upper() and exist_d.id != desk_id for exist_d in desks):
                raise HTTPException(status_code=400, detail="Desk number must be unique")
            updated_desk = Desk(id=desk_id, **desk_in.model_dump())
            desks[i] = updated_desk
            return updated_desk
    raise HTTPException(status_code=404, detail="Desk not found")

@app.delete("/desks/{desk_id}", status_code=204)
def delete_desk(desk_id: int):
    for i, d in enumerate(desks):
        if d.id == desk_id:
            desks.pop(i)
            return
    raise HTTPException(status_code=404, detail="Desk not found")

@app.post("/bookings", response_model=Booking, status_code=201)
def create_booking(booking_in: BookingCreate):
    desk = next((d for d in desks if d.id == booking_in.desk_id), None)
    if not desk:
        raise HTTPException(status_code=404, detail="Desk not found")
    
    if desk.status != DeskStatus.AVAILABLE:
        raise HTTPException(status_code=400, detail="Desk is not AVAILABLE")
    
    if any(b.desk_id == booking_in.desk_id and b.booking_date == booking_in.booking_date for b in bookings):
        raise HTTPException(status_code=400, detail="Desk is already booked for this date")
        
    new_id = max([b.id for b in bookings], default=0) + 1
    new_booking = Booking(id=new_id, **booking_in.model_dump())
    bookings.append(new_booking)
    return new_booking

@app.get("/bookings", response_model=List[Booking])
def get_bookings():
    return bookings