from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel
from app.models.job import JobStatus, StageName

class StageLogResponse(BaseModel):
    id: str
    stage_name: StageName
    sequence: int
    status: str
    progress_pct: float
    duration_sec: float
    logs: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class ProcessingJobResponse(BaseModel):
    id: str
    inspection_id: str
    status: JobStatus
    current_stage: StageName
    progress_pct: float
    worker_id: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    total_duration_sec: Optional[float] = None
    performance_metrics: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    created_at: datetime
    stages: List[StageLogResponse] = []

    class Config:
        from_attributes = True

class JobStartRequest(BaseModel):
    dataset_id: str
    enable_gpu: bool = False
    reprocess: bool = False
