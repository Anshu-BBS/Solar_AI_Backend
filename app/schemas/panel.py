from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel

class PanelBase(BaseModel):
    panel_custom_id: str
    block_code: Optional[str] = None
    inverter_code: Optional[str] = None
    string_code: Optional[str] = None
    row_num: Optional[int] = None
    col_num: Optional[int] = None
    centroid_lat: float
    centroid_lon: float
    polygon_geojson: Dict[str, Any]  # GeoJSON Geometry Polygon
    area_sqm: float = 2.1
    orientation_deg: float = 180.0
    nominal_power_w: float = 540.0

class PanelCreate(PanelBase):
    farm_id: str

class PanelUpdate(BaseModel):
    panel_custom_id: Optional[str] = None
    polygon_geojson: Optional[Dict[str, Any]] = None
    block_code: Optional[str] = None
    string_code: Optional[str] = None

class PanelInspectionResponse(BaseModel):
    id: str
    panel_id: str
    inspection_id: str
    min_temperature_c: Optional[float] = None
    max_temperature_c: Optional[float] = None
    mean_temperature_c: Optional[float] = None
    median_temperature_c: Optional[float] = None
    std_temperature_c: Optional[float] = None
    neighbor_avg_temperature_c: Optional[float] = None
    delta_temperature_c: Optional[float] = None
    hotspot_area_pct: float
    hotspot_area_sqm: float
    thermal_confidence: float
    has_anomaly: int
    fault_type: str
    fault_severity: str
    fault_confidence: float
    rgb_crop_key: Optional[str] = None
    thermal_crop_key: Optional[str] = None

    class Config:
        from_attributes = True

class PanelDetailResponse(PanelBase):
    id: str
    farm_id: str
    created_at: datetime
    current_inspection: Optional[PanelInspectionResponse] = None

    class Config:
        from_attributes = True

class PanelGeoJSONFeature(BaseModel):
    type: str = "Feature"
    geometry: Dict[str, Any]
    properties: Dict[str, Any]

class PanelGeoJSONCollection(BaseModel):
    type: str = "FeatureCollection"
    features: List[PanelGeoJSONFeature]
