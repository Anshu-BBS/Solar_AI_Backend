from typing import Optional, Any, Dict, List
from datetime import datetime
from pydantic import BaseModel

class ImageAssetResponse(BaseModel):
    id: str
    file_name: str
    asset_type: str
    file_size_bytes: int
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    altitude_m: Optional[float] = None
    relative_altitude_m: Optional[float] = None
    gimbal_pitch: Optional[float] = None
    gimbal_yaw: Optional[float] = None
    captured_at: Optional[datetime] = None
    rtk_status: Optional[str] = None
    is_radiometric: bool

    class Config:
        from_attributes = True

class DatasetValidationReport(BaseModel):
    total_files: int
    rgb_count: int
    thermal_count: int
    telemetry_files_count: int
    has_exif: bool
    has_gps: bool
    has_rtk: bool
    has_radiometric_thermal: bool
    camera_make: Optional[str] = None
    camera_model: Optional[str] = None
    status: str
    warnings: List[str] = []
    recommendations: List[str] = []
    spatial_coverage: Dict[str, Any] = {}

class DatasetResponse(BaseModel):
    id: str
    inspection_id: str
    name: str
    source_type: str
    total_files: int
    rgb_count: int
    thermal_count: int
    telemetry_file_count: int
    has_exif: bool
    has_gps: bool
    has_rtk: bool
    has_radiometric_thermal: bool
    camera_make: Optional[str] = None
    camera_model: Optional[str] = None
    validation_status: str
    validation_report: Optional[Dict[str, Any]] = None
    bbox_min_lat: Optional[float] = None
    bbox_max_lat: Optional[float] = None
    bbox_min_lon: Optional[float] = None
    bbox_max_lon: Optional[float] = None
    estimated_overlap_pct: Optional[float] = None
    created_at: datetime

    class Config:
        from_attributes = True
