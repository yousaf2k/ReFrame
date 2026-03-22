from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.job import Job
from app.services.video_processor import VideoProcessor
from app.services.detection_service import get_detection_service
from app.config import settings
from uuid import UUID
import os

router = APIRouter()

@router.post("/{job_id}/detect")
def detect_video(job_id: UUID, db: Session = Depends(get_db)):
    """
    Run YOLOv8 detection on uploaded video and generate crop data.

    This is a preview operation - doesn't process the video yet.
    Returns crop data that can be edited before final processing.
    """
    # Get job from database
    job = db.query(Job).filter(Job.id == job_id).first()

    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    # Check if file exists
    if not os.path.exists(job.file_path):
        raise HTTPException(status_code=404, detail="Video file not found")

    # Check if already detected
    if job.status == "detected":
        raise HTTPException(
            status_code=400,
            detail="Video already detected. Job status: detected"
        )

    if job.status == "detecting":
        raise HTTPException(
            status_code=400,
            detail="Detection is already in progress in the background."
        )

    if job.status not in ["pending", "detected"]:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot detect video with status: {job.status}"
        )

    try:
        from app.workers.celery_worker import detect_video_task
        
        # Update job status
        job.status = "detecting"
        job.current_stage = "queued"
        job.progress = 0
        db.commit()

        # Start background task
        task = detect_video_task.delay(str(job_id))

        return {
            "status": "detecting",
            "job_id": str(job_id),
            "task_id": task.id,
            "message": "Detection started in background"
        }

    except Exception as e:
        # Update job as failed
        job.status = "failed"
        job.error_message = str(e)
        db.commit()

        raise HTTPException(
            status_code=500,
            detail=f"Detection failed: {str(e)}"
        )


@router.put("/{job_id}/crop-data")
def update_crop_data(job_id: UUID, crop_data: dict, db: Session = Depends(get_db)):
    """
    Save user-edited crop data before processing.

    Allows users to modify the AI-generated crop data before
    final video processing.
    """
    # Get job from database
    job = db.query(Job).filter(Job.id == job_id).first()

    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    # Check if job is in valid state for editing
    if job.status not in ["detected", "completed"]:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot update crop data for job with status: {job.status}"
        )
    try:
        # Save the edited crop data
        output_dir = os.path.join(settings.COMPLETED_DIR, str(job.id))
        os.makedirs(output_dir, exist_ok=True)

        crop_data_path = os.path.join(output_dir, f"{job.id}_crop_data_edited.json")

        import json
        with open(crop_data_path, 'w') as f:
            json.dump(crop_data, f, indent=2)

        return {
            "status": "updated",
            "job_id": str(job_id),
            "message": "Crop data updated successfully",
            "crop_data_path": crop_data_path
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to save crop data: {str(e)}"
        )


@router.delete("/{job_id}/crop-data")
def reset_crop_data(job_id: UUID, db: Session = Depends(get_db)):
    """
    Reset crop data to AI defaults by deleting the edited version.
    """
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    output_dir = os.path.join(settings.COMPLETED_DIR, str(job_id))
    edited_crop_data_path = os.path.join(output_dir, f"{job_id}_crop_data_edited.json")

    if os.path.exists(edited_crop_data_path):
        try:
            os.remove(edited_crop_data_path)
            return {"status": "reset", "message": "Crop data reset to AI defaults"}
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to reset: {str(e)}")
    
    return {"status": "no_change", "message": "No edited crop data found"}
