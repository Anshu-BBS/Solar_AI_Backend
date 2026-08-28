import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, Float, ForeignKey, Integer, JSON
from sqlalchemy.orm import relationship
from app.database import Base

class Panel(Base):
    __tablename__ = "panels"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    farm_id = Column(String(36), ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Stable Topological / Geometric Identifier (e.g. B01-INV01-S03-P12)
    panel_custom_id = Column(String(100), nullable=False, index=True)
    block_code = Column(String(50), nullable=True)
    inverter_code = Column(String(50), nullable=True)
    string_code = Column(String(50), nullable=True)
    row_num = Column(Integer, nullable=True)
    col_num = Column(Integer, nullable=True)
    
    # Spatial coordinates & polygon (WGS84 EPSG:4326 GeoJSON Polygon)
    centroid_lat = Column(Float, nullable=False, index=True)
    centroid_lon = Column(Float, nullable=False, index=True)
    polygon_geojson = Column(JSON, nullable=False)  # [[lon, lat], [lon, lat], ...]
    area_sqm = Column(Float, default=2.1)
    orientation_deg = Column(Float, default=180.0)  # Solar tilt / azimuth
    nominal_power_w = Column(Float, default=540.0)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    farm = relationship("Farm", back_populates="panels")
    inspections = relationship("PanelInspection", back_populates="panel", cascade="all, delete-orphan")

class PanelInspection(Base):
    __tablename__ = "panel_inspections"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    panel_id = Column(String(36), ForeignKey("panels.id", ondelete="CASCADE"), nullable=False, index=True)
    inspection_id = Column(String(36), ForeignKey("inspections.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Quantitative Thermal Metrics
    min_temperature_c = Column(Float, nullable=True)
    max_temperature_c = Column(Float, nullable=True)
    mean_temperature_c = Column(Float, nullable=True)
    median_temperature_c = Column(Float, nullable=True)
    std_temperature_c = Column(Float, nullable=True)
    neighbor_avg_temperature_c = Column(Float, nullable=True)
    delta_temperature_c = Column(Float, nullable=True)  # max_temp - neighbor_avg_temp
    hotspot_area_pct = Column(Float, default=0.0)
    hotspot_area_sqm = Column(Float, default=0.0)
    thermal_confidence = Column(Float, default=1.0)
    
    # Status & Fault Flags
    has_anomaly = Column(Integer, default=0)  # 0 = Normal, 1 = Suspect/Anomaly
    fault_type = Column(String(100), default="NONE")  # HOTSPOT, BYPASS_DIODE, STRING_FAILURE, CELL_FAULT, SOILING, NONE
    fault_severity = Column(String(50), default="NORMAL")  # NORMAL, LOW, MEDIUM, HIGH, CRITICAL
    fault_confidence = Column(Float, default=0.0)
    
    # Visual / Thermal Crops (relative storage keys)
    rgb_crop_key = Column(String(500), nullable=True)
    thermal_crop_key = Column(String(500), nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    panel = relationship("Panel", back_populates="inspections")
    inspection = relationship("Inspection", back_populates="panel_inspections")
    anomalies = relationship("Anomaly", back_populates="panel_inspection", cascade="all, delete-orphan")
