from typing import Optional, Any, Dict
from datetime import datetime
from pydantic import BaseModel

class InspectionBase(BaseModel):
    title: str
    inspection_date: Optional[datetime] = None
    operator_name: Optional[str] = None
    drone_model: Optional[str] = "DJI Matrice 4T"
    ambient_temp_c: Optional[float] = 32.0
    solar_irradiance_wm2: Optional[float] = 850.0
    wind_speed_ms: Optional[float] = 3.2
    flight_altitude_m: Optional[float] = 30.0

class InspectionCreate(InspectionBase):
    farm_id: str

class InspectionUpdate(BaseModel):
    title: Optional[str] = None
    operator_name: Optional[str] = None
    ambient_temp_c: Optional[float] = None
    solar_irradiance_wm2: Optional[float] = None
    status: Optional[str] = None

class InspectionResponse(InspectionBase):
    id: str
    farm_id: str
    total_panels_detected: int
    normal_panels_count: int
    anomalous_panels_count: int
    critical_faults_count: int
    average_panel_temp_c: float
    max_recorded_temp_c: float
    rgb_orthomosaic_key: Optional[str] = None
    thermal_orthomosaic_key: Optional[str] = None
    bounds_geojson: Optional[Dict[str, Any]] = None
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
