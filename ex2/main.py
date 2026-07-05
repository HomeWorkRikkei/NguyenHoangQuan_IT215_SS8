import re
from datetime import date
from enum import Enum
from typing import List, Optional
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field, EmailStr

app = FastAPI(title="IT Asset Management API")

class AssetStatus(str, Enum):
    READY = "READY"
    ALLOCATED = "ALLOCATED"
    REPAIRING = "REPAIRING"
    SCRAPPED = "SCRAPPED"

class Asset(BaseModel):
    id: int
    serial_number: str
    model: str = Field(..., min_length=2, max_length=255)
    stock_available: int = Field(..., ge=0)
    status: AssetStatus

class AssetCreate(BaseModel):
    serial_number: str
    model: str = Field(..., min_length=2, max_length=255)
    stock_available: int = Field(..., ge=0)
    status: AssetStatus

class Allocation(BaseModel):
    id: int
    asset_id: int
    employee_email: str
    allocated_quantity: int = Field(..., gt=0)
    start_date: date
    duration_months: int = Field(..., ge=1, le=12)

class AllocationCreate(BaseModel):
    asset_id: int
    employee_email: str
    allocated_quantity: int = Field(..., gt=0)
    start_date: date
    duration_months: int = Field(..., ge=1, le=12)

assets_db: List[Asset] = [
    Asset(id=1, serial_number="SN-MAC-01", model="MacBook Pro M3", stock_available=5, status=AssetStatus.READY),
    Asset(id=2, serial_number="SN-DELL-02", model="Dell UltraSharp 27", stock_available=10, status=AssetStatus.READY),
    Asset(id=3, serial_number="SN-THINK-03", model="ThinkPad X1 Carbon", stock_available=0, status=AssetStatus.REPAIRING)
]

allocations_db: List[Allocation] = [
    Allocation(id=1, asset_id=1, employee_email="dev.nguyen@company.com", allocated_quantity=1, start_date=date(2026, 7, 1), duration_months=12)
]

EMAIL_REGEX = r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$"

@app.post("/assets", response_model=Asset, status_code=201)
def create_asset(asset_in: AssetCreate):
    if any(a.serial_number.upper() == asset_in.serial_number.upper() for a in assets_db):
        raise HTTPException(status_code=400, detail="Serial number must be unique")
    new_id = max([a.id for a in assets_db], default=0) + 1
    new_asset = Asset(id=new_id, **asset_in.model_dump())
    assets_db.append(new_asset)
    return new_asset

@app.get("/assets", response_model=List[Asset])
def get_assets(
    keyword: Optional[str] = Query(None),
    status: Optional[AssetStatus] = Query(None),
    min_stock: Optional[int] = Query(None)
):
    result = assets_db
    if keyword:
        kw = keyword.lower()
        result = [a for a in result if kw in a.serial_number.lower() or kw in a.model.lower()]
    if status:
        result = [a for a in result if a.status == status]
    if min_stock is not None:
        result = [a for a in result if a.stock_available >= min_stock]
    return result

@app.get("/assets/{asset_id}", response_model=Asset)
def get_asset(asset_id: int):
    for a in assets_db:
        if a.id == asset_id:
            return a
    raise HTTPException(status_code=404, detail="Asset not found")

@app.put("/assets/{asset_id}", response_model=Asset)
def update_asset(asset_id: int, asset_in: AssetCreate):
    for i, a in enumerate(assets_db):
        if a.id == asset_id:
            if any(exist_a.serial_number.upper() == asset_in.serial_number.upper() and exist_a.id != asset_id for exist_a in assets_db):
                raise HTTPException(status_code=400, detail="Serial number must be unique")
            updated_asset = Asset(id=asset_id, **asset_in.model_dump())
            assets_db[i] = updated_asset
            return updated_asset
    raise HTTPException(status_code=404, detail="Asset not found")

@app.delete("/assets/{asset_id}")
def delete_asset(asset_id: int):
    for i, a in enumerate(assets_db):
        if a.id == asset_id:
            assets_db.pop(i)
            return {"message": "Asset deleted successfully"}
    raise HTTPException(status_code=404, detail="Asset not found")

@app.post("/allocations", response_model=Allocation, status_code=201)
def create_allocation(alloc_in: AllocationCreate):
    if not re.match(EMAIL_REGEX, alloc_in.employee_email):
        raise HTTPException(status_code=400, detail="Invalid employee email format")
    
    asset = next((a for a in assets_db if a.id == alloc_in.asset_id), None)
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    
    if asset.status != AssetStatus.READY:
        raise HTTPException(status_code=400, detail="Asset status must be READY")
        
    if alloc_in.allocated_quantity > asset.stock_available:
        raise HTTPException(status_code=400, detail="Requested quantity exceeds available stock")
        
    asset.stock_available -= alloc_in.allocated_quantity
    if asset.stock_available == 0:
        asset.status = AssetStatus.ALLOCATED
        
    new_id = max([al.id for al in allocations_db], default=0) + 1
    new_alloc = Allocation(id=new_id, **alloc_in.model_dump())
    allocations_db.append(new_alloc)
    return new_alloc

@app.get("/allocations", response_model=List[Allocation])
def get_allocations():
    return allocations_db