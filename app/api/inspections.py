from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.inspection import Inspection
from app.models.farm import Farm
from app.models.panel import Panel, PanelInspection
from app.schemas.inspection import InspectionCreate, InspectionUpdate, InspectionResponse
from app.schemas.panel import PanelGeoJSONCollection, PanelGeoJSONFeature

router = APIRouter(prefix="/inspections", tags=["Inspections"])

@router.get("", response_model=List[InspectionResponse])
def list_inspections(farm_id: Optional[str] = Query(None), db: Session = Depends(get_db)):
    query = db.query(Inspection)
    if farm_id:
        query = query.filter(Inspection.farm_id == farm_id)
    return query.order_by(Inspection.inspection_date.desc()).all()

@router.post("", response_model=InspectionResponse)
def create_inspection(insp_in: InspectionCreate, db: Session = Depends(get_db)):
    farm = db.query(Farm).filter(Farm.id == insp_in.farm_id).first()
    if not farm:
        raise HTTPException(status_code=404, detail="Farm not found")

    inspection = Inspection(
        farm_id=insp_in.farm_id,
        title=insp_in.title,
        inspection_date=insp_in.inspection_date,
        operator_name=insp_in.operator_name,
        drone_model=insp_in.drone_model,
        ambient_temp_c=insp_in.ambient_temp_c,
        solar_irradiance_wm2=insp_in.solar_irradiance_wm2,
        wind_speed_ms=insp_in.wind_speed_ms,
        flight_altitude_m=insp_in.flight_altitude_m,
        status="PLANNED"
    )
    db.add(inspection)
    db.commit()
    db.refresh(inspection)
    return inspection

@router.get("/{inspection_id}", response_model=InspectionResponse)
def get_inspection(inspection_id: str, db: Session = Depends(get_db)):
    inspection = db.query(Inspection).filter(Inspection.id == inspection_id).first()
    if not inspection:
        raise HTTPException(status_code=404, detail="Inspection not found")
    return inspection

@router.get("/{inspection_id}/geojson")
def get_inspection_panels_geojson(inspection_id: str, db: Session = Depends(get_db)):
    """
    Returns GeoJSON FeatureCollection of all panels for high-performance MapLibre / Leaflet map rendering.
    """
    inspection = db.query(Inspection).filter(Inspection.id == inspection_id).first()
    if not inspection:
        raise HTTPException(status_code=404, detail="Inspection not found")

    panel_insps = (
        db.query(PanelInspection, Panel)
        .join(Panel, PanelInspection.panel_id == Panel.id)
        .filter(PanelInspection.inspection_id == inspection_id)
        .all()
    )

    features = []
    for p_insp, panel in panel_insps:
        feature = {
            "type": "Feature",
            "geometry": panel.polygon_geojson,
            "properties": {
                "id": panel.id,
                "panel_inspection_id": p_insp.id,
                "panel_custom_id": panel.panel_custom_id,
                "block_code": panel.block_code,
                "string_code": panel.string_code,
                "row_num": panel.row_num,
                "col_num": panel.col_num,
                "centroid_lat": panel.centroid_lat,
                "centroid_lon": panel.centroid_lon,
                "min_temp_c": p_insp.min_temperature_c,
                "max_temp_c": p_insp.max_temperature_c,
                "mean_temp_c": p_insp.mean_temperature_c,
                "delta_temp_c": p_insp.delta_temperature_c,
                "has_anomaly": p_insp.has_anomaly,
                "fault_type": p_insp.fault_type,
                "fault_severity": p_insp.fault_severity,
                "rgb_crop_key": p_insp.rgb_crop_key,
                "thermal_crop_key": p_insp.thermal_crop_key
            }
        }
        features.append(feature)

    return {
        "type": "FeatureCollection",
        "features": features
    }
