import enum
import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, Float, ForeignKey, Enum, Text, JSON
from sqlalchemy.orm import relationship
from app.database import Base

class AnomalyType(str, enum.Enum):
    HOTSPOT = "HOTSPOT"
    BYPASS_DIODE = "BYPASS_DIODE"
    STRING_OUTAGE = "STRING_OUTAGE"
    CELL_FAULT = "CELL_FAULT"
    DISCONNECTED_MODULE = "DISCONNECTED_MODULE"
    SOILING_SHADING = "SOILING_SHADING"
    PID_DEGRADATION = "PID_DEGRADATION"
    PHYSICAL_DAMAGE = "PHYSICAL_DAMAGE"
    UNKNOWN = "UNKNOWN"

class SeverityLevel(str, enum.Enum):
    LOW = "LOW"            # Class 1: Delta T < 10 C (Monitor)
    MEDIUM = "MEDIUM"      # Class 2: 10 C <= Delta T < 20 C (Schedule Repair)
    HIGH = "HIGH"          # Class 3: 20 C <= Delta T < 30 C (Urgent)
    CRITICAL = "CRITICAL"  # Class 3: Delta T >= 30 C or T_max > 75 C (Immediate intervention)

class AnomalyStatus(str, enum.Enum):
    DETECTED = "DETECTED"
    CONFIRMED = "CONFIRMED"
    REJECTED = "REJECTED"
    WORK_ORDER_CREATED = "WORK_ORDER_CREATED"
    RESOLVED = "RESOLVED"

class Anomaly(Base):
    __tablename__ = "anomalies"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    panel_inspection_id = Column(String(36), ForeignKey("panel_inspections.id", ondelete="CASCADE"), nullable=False, index=True)
    
    anomaly_type = Column(Enum(AnomalyType), default=AnomalyType.HOTSPOT, nullable=False)
    severity = Column(Enum(SeverityLevel), default=SeverityLevel.MEDIUM, nullable=False)
    confidence = Column(Float, default=0.85)
    
    # Explainable Rule Engine Evidence
    rule_name = Column(String(100), nullable=False)
    rule_description = Column(Text, nullable=True)
    evidence_data = Column(JSON, nullable=True)  # {delta_temp, max_temp, neighbor_mean, affected_area_pct}
    
    status = Column(Enum(AnomalyStatus), default=AnomalyStatus.DETECTED, nullable=False)
    manual_notes = Column(Text, nullable=True)
    verified_by_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    panel_inspection = relationship("PanelInspection", back_populates="anomalies")
    work_orders = relationship("WorkOrder", back_populates="anomaly", cascade="all, delete-orphan")
