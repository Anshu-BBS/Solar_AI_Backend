from typing import Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel
from app.models.anomaly import AnomalyType, SeverityLevel, AnomalyStatus

class AnomalyBase(BaseModel):
    anomaly_type: AnomalyType
    severity: SeverityLevel
    confidence: float = 0.85
    rule_name: str
    rule_description: Optional[str] = None
    evidence_data: Optional[Dict[str, Any]] = None

class AnomalyUpdate(BaseModel):
    anomaly_type: Optional[AnomalyType] = None
    severity: Optional[SeverityLevel] = None
    status: Optional[AnomalyStatus] = None
    manual_notes: Optional[str] = None

class AnomalyResponse(AnomalyBase):
    id: str
    panel_inspection_id: str
    status: AnomalyStatus
    manual_notes: Optional[str] = None
    verified_by_user_id: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    # Extra populated fields for UI
    panel_custom_id: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    max_temperature_c: Optional[float] = None
    delta_temperature_c: Optional[float] = None

    class Config:
        from_attributes = True
