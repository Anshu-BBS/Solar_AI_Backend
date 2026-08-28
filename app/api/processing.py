from typing import List
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.job import ProcessingJob, JobStatus, StageName
from app.models.inspection import Inspection
from app.schemas.job import ProcessingJobResponse, JobStartRequest
from app.services.job_runner import PipelineJobRunner

router = APIRouter(prefix="/processing", tags=["Processing"])

@router.post("/jobs", response_model=ProcessingJobResponse)
def trigger_processing_job(
    inspection_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    inspection = db.query(Inspection).filter(Inspection.id == inspection_id).first()
    if not inspection:
        raise HTTPException(status_code=404, detail="Inspection not found")

    job = ProcessingJob(
        inspection_id=inspection_id,
        status=JobStatus.QUEUED,
        current_stage=StageName.VALIDATING,
        progress_pct=0.0
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    # Launch background state machine execution
    background_tasks.add_task(run_job_async, job.id)
    return job

def run_job_async(job_id: str):
    from app.database import SessionLocal
    db = SessionLocal()
    try:
        PipelineJobRunner.execute_job(db, job_id)
    finally:
        db.close()

@router.get("/jobs/{job_id}", response_model=ProcessingJobResponse)
def get_job_status(job_id: str, db: Session = Depends(get_db)):
    job = db.query(ProcessingJob).filter(ProcessingJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Processing job not found")
    return job

@router.get("/inspections/{inspection_id}/jobs", response_model=List[ProcessingJobResponse])
def get_inspection_jobs(inspection_id: str, db: Session = Depends(get_db)):
    jobs = (
        db.query(ProcessingJob)
        .filter(ProcessingJob.inspection_id == inspection_id)
        .order_by(ProcessingJob.created_at.desc())
        .all()
    )
    return jobs
