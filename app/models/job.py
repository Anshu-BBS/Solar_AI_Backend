import enum
import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, Float, ForeignKey, Integer, Enum, Text, JSON
from sqlalchemy.orm import relationship
from app.database import Base

class JobStatus(str, enum.Enum):
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    PARTIAL_SUCCESS = "PARTIAL_SUCCESS"

class StageName(str, enum.Enum):
    UPLOADED = "UPLOADED"
    VALIDATING = "VALIDATING"
    VALIDATED = "VALIDATED"
    INGESTING = "INGESTING"
    STITCHING = "STITCHING"
    THERMAL_PROCESSING = "THERMAL_PROCESSING"
    REGISTRATION = "REGISTRATION"
    PANEL_DETECTION = "PANEL_DETECTION"
    THERMAL_ANALYSIS = "THERMAL_ANALYSIS"
    ANOMALY_DETECTION = "ANOMALY_DETECTION"
    REPORT_GENERATION = "REPORT_GENERATION"
    COMPLETED = "COMPLETED"

class ProcessingJob(Base):
    __tablename__ = "processing_jobs"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    inspection_id = Column(String(36), ForeignKey("inspections.id", ondelete="CASCADE"), nullable=False, index=True)
    status = Column(Enum(JobStatus), default=JobStatus.QUEUED, nullable=False)
    current_stage = Column(Enum(StageName), default=StageName.UPLOADED, nullable=False)
    progress_pct = Column(Float, default=0.0)
    worker_id = Column(String(100), nullable=True)
    
    # Benchmarking metrics
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    total_duration_sec = Column(Float, nullable=True)
    performance_metrics = Column(JSON, nullable=True)
    error_message = Column(Text, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    inspection = relationship("Inspection", back_populates="processing_jobs")
    stages = relationship("ProcessingStageLog", back_populates="job", cascade="all, delete-orphan", order_by="ProcessingStageLog.sequence")

class ProcessingStageLog(Base):
    __tablename__ = "processing_stage_logs"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    job_id = Column(String(36), ForeignKey("processing_jobs.id", ondelete="CASCADE"), nullable=False, index=True)
    stage_name = Column(Enum(StageName), nullable=False)
    sequence = Column(Integer, nullable=False)
    status = Column(String(50), default="PENDING")  # PENDING, RUNNING, COMPLETED, FAILED, SKIPPED
    progress_pct = Column(Float, default=0.0)
    duration_sec = Column(Float, default=0.0)
    logs = Column(Text, nullable=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)

    job = relationship("ProcessingJob", back_populates="stages")
