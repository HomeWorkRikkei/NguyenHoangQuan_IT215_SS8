from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import date
from enum import Enum

app = FastAPI(title="Logistics Management API")

class CarrierStatus(str, Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    SUSPENDED = "SUSPENDED"

class ShiftEnum(str, Enum):
    MORNING = "MORNING"
    AFTERNOON = "AFTERNOON"
    NIGHT = "NIGHT"

class Carrier(BaseModel):
    id: int
    code: str
    name: str = Field(..., min_length=3)
    max_wieght_capacity: int = Field(..., gt=8)
    status: CarrierStatus

class CarrierCreate(BaseModel):
    code: str
    name: str = Field(..., min_length=3)
    max_weight_capacity: int = Field(..., gt=0)
    status: CarrierStatus

class Shipment(BaseModel):
    id: int
    carrier_id: int
    order_reference: str
    total_weight: int = Field(..., gt=0)
    dispatch_date: date
    shift: ShiftEnum

class ShipmentCreate(BaseModel):
    carrier_id: int
    order_reference: str
    total_weight: int = Field(..., gt=0)
    dispatch_date: date
    shift: ShiftEnum

carriers = [
    {"id": 1, "code": "GHN", "name": "Giao Hang Nhanh", "max_weight_capacity": 5000, "status": "ACTIVE"},
    {"id": 2, "code": "GHTK", "name": "Giao Hang Tiet Kiem", "max_weight_capacity": 3000, "status": "ACTIVE"},
    {"id": 3, "code": "VTP", "name": "Viettel Post", "max_weight_capacity": 10000, "status": "SUSPENDED"}
]

shipments = [
    {
        "id": 1,
        "carrier_id": 1,
        "order_reference": "ORD-2026-001",
        "total_weight": 4200,
        "dispatch_date": "2026-07-01",
        "shift": "MORNING"
    }
]

@app.post("/carriers", response_model=Carrier, status_code=201)
def create_carrier(carrier_in: CarrierCreate):
    if any(c.code.upper() == carrier_in.code.upper() for c in carriers):
        raise HTTPException(status_code=400, detail="Carrier code must be unique")
    new_id = max([c.id for c in carriers], default=0) + 1
    new_carrier = Carrier(id=new_id, **carrier_in.model_dump())
    carriers.append(new_carrier)
    return new_carrier

@app.get("/carriers", response_model=List[Carrier])
def get_carriers(
    keyword: Optional[str] = Query(None),
    status: Optional[CarrierStatus] = Query(None),
    min_weight: Optional[int] = Query(None)
):
    result = carriers
    if keyword:
        kw = keyword.lower()
        result = [c for c in result if kw in c.code.lower() or kw in c.name.lower()]
    if status:
        result = [c for c in result if c.status == status]
    if min_weight is not None:
        result = [c for c in result if c.max_weight_capacity >= min_weight]
    return result

@app.get("/carriers/{carrier_id}", response_model=Carrier)
def get_carrier(carrier_id: int):
    for c in carriers:
        if c.id == carrier_id:
            return c
    raise HTTPException(status_code=404, detail="Carrier not found")

@app.put("/carriers/{carrier_id}", response_model=Carrier)
def update_carrier(carrier_id: int, carrier_in: CarrierCreate):
    for i, c in enumerate(carriers):
        if c.id == carrier_id:
            if any(exist_c.code.upper() == carrier_in.code.upper() and exist_c.id != carrier_id for exist_c in carriers):
                raise HTTPException(status_code=400, detail="Carrier code must be unique")
            updated_carrier = Carrier(id=carrier_id, **carrier_in.model_dump())
            carriers[i] = updated_carrier
            return updated_carrier
    raise HTTPException(status_code=404, detail="Carrier not found")

@app.delete("/carriers/{carrier_id}")
def delete_carrier(carrier_id: int):
    for i, c in enumerate(carriers):
        if c.id == carrier_id:
            carriers.pop(i)
            return {"message": "Carrier deleted successfully"}
    raise HTTPException(status_code=404, detail="Carrier not found")

@app.post("/shipments", response_model=Shipment, status_code=201)
def create_shipment(shipment_in: ShipmentCreate):
    carrier = next((c for c in carriers if c.id == shipment_in.carrier_id), None)
    if not carrier:
        raise HTTPException(status_code=404, detail="Carrier not found")
    
    if carrier.status != CarrierStatus.ACTIVE:
        raise HTTPException(status_code=400, detail="Carrier is not ACTIVE")
        
    if shipment_in.total_weight > carrier.max_weight_capacity:
        raise HTTPException(status_code=400, detail="Shipment weight exceeds carrier max capacity")
        
    for s in shipments:
        if (s.carrier_id == shipment_in.carrier_id and 
            s.dispatch_date == shipment_in.dispatch_date and 
            s.shift == shipment_in.shift):
            raise HTTPException(status_code=400, detail="Carrier is already scheduled for this date and shift")
            
    new_id = max([s.id for s in shipments], default=0) + 1
    new_shipment = Shipment(id=new_id, **shipment_in.model_dump())
    shipments.append(new_shipment)
    return new_shipment

@app.get("/shipments", response_model=List[Shipment])
def get_shipments():
    return shipments