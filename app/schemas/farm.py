from typing import Optional, List, Any, Dict
from datetime import datetime
from pydantic import BaseModel

class BlockResponse(BaseModel):
    id: str
    name: str
    block_code: str

    class Config:
        from_attributes = True

class FarmBase(BaseModel):
    name: str
    description: Optional[str] = None
    capacity_mw: float = 0.0
    area_acres: float = 10.0
    location_name: Optional[str] = None
    center_latitude: float = 21.5265
    center_longitude: float = 73.3272
    boundary_geojson: Optional[Dict[str, Any]] = None

class FarmCreate(FarmBase):
    pass

class FarmUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    capacity_mw: Optional[float] = None
    area_acres: Optional[float] = None
    location_name: Optional[str] = None
    center_latitude: Optional[float] = None
    center_longitude: Optional[float] = None
    boundary_geojson: Optional[Dict[str, Any]] = None

class FarmResponse(FarmBase):
    id: str
    org_id: str
    created_at: datetime
    updated_at: datetime
    blocks: List[BlockResponse] = []

    class Config:
        from_attributes = True
