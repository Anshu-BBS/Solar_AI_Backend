from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.farm import Farm, Block, Inverter, SolarString
from app.models.organization import Organization
from app.models.user import User
from app.schemas.farm import FarmCreate, FarmUpdate, FarmResponse, BlockResponse
from app.core.security import get_current_user

router = APIRouter(prefix="/farms", tags=["Farms"])

@router.get("", response_model=List[FarmResponse])
def list_farms(db: Session = Depends(get_db)):
    farms = db.query(Farm).all()
    return farms

@router.post("", response_model=FarmResponse)
def create_farm(farm_in: FarmCreate, db: Session = Depends(get_db)):
    org = db.query(Organization).first()
    if not org:
        org = Organization(name="HeliScan Solar O&M", slug="heliscan-solar")
        db.add(org)
        db.commit()
        db.refresh(org)

    farm = Farm(
        org_id=org.id,
        name=farm_in.name,
        description=farm_in.description,
        capacity_mw=farm_in.capacity_mw,
        area_acres=farm_in.area_acres,
        location_name=farm_in.location_name,
        center_latitude=farm_in.center_latitude,
        center_longitude=farm_in.center_longitude,
        boundary_geojson=farm_in.boundary_geojson
    )
    db.add(farm)
    db.commit()
    db.refresh(farm)

    # Auto-create standard blocks
    for b_idx in [1, 2]:
        b = Block(farm_id=farm.id, name=f"Block {chr(64+b_idx)}", block_code=f"B{b_idx:02d}")
        db.add(b)
    db.commit()
    db.refresh(farm)
    return farm

@router.get("/{farm_id}", response_model=FarmResponse)
def get_farm(farm_id: str, db: Session = Depends(get_db)):
    farm = db.query(Farm).filter(Farm.id == farm_id).first()
    if not farm:
        raise HTTPException(status_code=404, detail="Farm not found")
    return farm

@router.patch("/{farm_id}", response_model=FarmResponse)
def update_farm(farm_id: str, farm_in: FarmUpdate, db: Session = Depends(get_db)):
    farm = db.query(Farm).filter(Farm.id == farm_id).first()
    if not farm:
        raise HTTPException(status_code=404, detail="Farm not found")

    for field, value in farm_in.dict(exclude_unset=True).items():
        setattr(farm, field, value)

    db.commit()
    db.refresh(farm)
    return farm
