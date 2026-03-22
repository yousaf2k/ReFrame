from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from uuid import UUID
import os

from app.database import get_db
from app.models.job import Job
from app.schemas.job import JobResponse
from app.config import settings

router = APIRouter()


@router.get("/{job_id}", response_model=JobResponse)
async def start_processing(
    job_id: UUID,
    db: Session = Depends(get_db)
):
    """
    Start processing a video job.

    This endpoint triggers the Celery background task for video processing.
    """
    # Get job from database
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    # Check if file exists
    if not os.path.exists(job.file_path):
        raise HTTPException(status_code=404, detail="Video file not found")

    # Check if already processing or completed
    if job.status in ["processing", "completed"]:
        return job

    # Update job status to processing
    job.status = "processing"
    job.current_stage = "queued"
    job.progress = 0
    db.commit()

    # Trigger Celery task
    try:
        from app.workers.celery_worker import process_video_task
        task = process_video_task.delay(str(job_id))

        response = JobResponse.model_validate(job).dict()
        response["task_id"] = task.id
        return response
    except Exception as e:
        job.status = "failed"
        job.error_message = f"Failed to queue processing task: {str(e)}"
        db.commit()
        raise HTTPException(status_code=500, detail=job.error_message)


@router.post("/{job_id}/cancel")
async def cancel_processing(
    job_id: UUID,
    db: Session = Depends(get_db)
):
    """
    Cancel a processing job.
    """
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if job.status == "completed":
        raise HTTPException(status_code=400, detail="Cannot cancel completed job")

    # Revoke Celery task if exists
    try:
        from app.workers.celery_worker import celery_app
        # Revoke task if running
        # Note: This requires storing task_id with the job
        pass
    except Exception:
        pass

    # Update job status
    job.status = "cancelled"
    job.current_stage = "cancelled"
    db.commit()

    return {"message": "Job cancelled", "job_id": str(job_id)}
