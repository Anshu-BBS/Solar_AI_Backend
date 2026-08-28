import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, Float, ForeignKey, Text, JSON, Integer
from sqlalchemy.orm import relationship
from app.database import Base

class Inspection(Base):
    __tablename__ = "inspections"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    farm_id = Column(String(36), ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    inspection_date = Column(DateTime, default=datetime.utcnow, nullable=False)
    operator_name = Column(String(100), nullable=True)
    drone_model = Column(String(100), nullable=True, default="DJI Matrice 4T")
    
    # Environmental & Flight telemetry
    ambient_temp_c = Column(Float, nullable=True, default=32.0)
    solar_irradiance_wm2 = Column(Float, nullable=True, default=850.0)
    wind_speed_ms = Column(Float, nullable=True, default=3.2)
    flight_altitude_m = Column(Float, nullable=True, default=30.0)
    
    # Summary Metrics
    total_panels_detected = Column(Integer, default=0)
    normal_panels_count = Column(Integer, default=0)
    anomalous_panels_count = Column(Integer, default=0)
    critical_faults_count = Column(Integer, default=0)
    average_panel_temp_c = Column(Float, default=0.0)
    max_recorded_temp_c = Column(Float, default=0.0)
    
    # Raster map paths (relative storage keys)
    rgb_orthomosaic_key = Column(String(500), nullable=True)
    thermal_orthomosaic_key = Column(String(500), nullable=True)
    bounds_geojson = Column(JSON, nullable=True)
    
    status = Column(String(50), default="PLANNED")  # PLANNED, IN_PROGRESS, PROCESSED, COMPLETED
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    farm = relationship("Farm", back_populates="inspections")
    datasets = relationship("Dataset", back_populates="inspection", cascade="all, delete-orphan")
    panel_inspections = relationship("PanelInspection", back_populates="inspection", cascade="all, delete-orphan")
    processing_jobs = relationship("ProcessingJob", back_populates="inspection", cascade="all, delete-orphan")
