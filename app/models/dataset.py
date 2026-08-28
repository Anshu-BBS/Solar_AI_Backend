import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, Float, ForeignKey, Integer, Boolean, JSON
from sqlalchemy.orm import relationship
from app.database import Base

class Dataset(Base):
    __tablename__ = "datasets"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    inspection_id = Column(String(36), ForeignKey("inspections.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    source_type = Column(String(50), default="ZIP_UPLOAD")  # ZIP_UPLOAD, FOLDER_UPLOAD, ONEDRIVE, GDRIVE
    total_files = Column(Integer, default=0)
    rgb_count = Column(Integer, default=0)
    thermal_count = Column(Integer, default=0)
    telemetry_file_count = Column(Integer, default=0)
    
    # Data Profiling & Validation flags
    has_exif = Column(Boolean, default=False)
    has_gps = Column(Boolean, default=False)
    has_rtk = Column(Boolean, default=False)
    has_radiometric_thermal = Column(Boolean, default=False)
    camera_make = Column(String(100), nullable=True)
    camera_model = Column(String(100), nullable=True)
    validation_status = Column(String(50), default="PENDING")  # PENDING, VALIDATED, WARNING, INVALID
    validation_report = Column(JSON, nullable=True)
    
    # Coverage bounding box
    bbox_min_lat = Column(Float, nullable=True)
    bbox_max_lat = Column(Float, nullable=True)
    bbox_min_lon = Column(Float, nullable=True)
    bbox_max_lon = Column(Float, nullable=True)
    estimated_overlap_pct = Column(Float, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    inspection = relationship("Inspection", back_populates="datasets")
    image_assets = relationship("ImageAsset", back_populates="dataset", cascade="all, delete-orphan")

class ImageAsset(Base):
    __tablename__ = "image_assets"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    dataset_id = Column(String(36), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, index=True)
    file_name = Column(String(255), nullable=False)
    file_key = Column(String(500), nullable=False)
    asset_type = Column(String(20), default="RGB")  # RGB, THERMAL, RTK_LOG, METADATA
    file_size_bytes = Column(Integer, default=0)
    width = Column(Integer, nullable=True)
    height = Column(Integer, nullable=True)
    
    # Geospatial & RTK metadata
    latitude = Column(Float, nullable=True, index=True)
    longitude = Column(Float, nullable=True, index=True)
    altitude_m = Column(Float, nullable=True)
    relative_altitude_m = Column(Float, nullable=True)
    gimbal_pitch = Column(Float, nullable=True)
    gimbal_yaw = Column(Float, nullable=True)
    gimbal_roll = Column(Float, nullable=True)
    flight_yaw = Column(Float, nullable=True)
    captured_at = Column(DateTime, nullable=True)
    rtk_status = Column(String(50), nullable=True)
    
    # Radiometric metadata
    is_radiometric = Column(Boolean, default=False)
    raw_meta = Column(JSON, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    dataset = relationship("Dataset", back_populates="image_assets")
