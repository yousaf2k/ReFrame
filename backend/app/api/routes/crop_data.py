from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.job import Job
from uuid import UUID
import os
import json
from app.config import settings

router = APIRouter()

@router.get("/{job_id}")
def get_crop_data(job_id: UUID, db: Session = Depends(get_db)):
    """
    Get the crop detection data for a job.

    Returns the bounding boxes and crop regions calculated during processing.
    """
    # Get job from database
    job = db.query(Job).filter(Job.id == job_id).first()

    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    # Check if job is completed or detected (crop data available after detection)
    if job.status not in ["completed", "detected"]:
        raise HTTPException(
            status_code=400,
            detail=f"Crop data not available. Job status: {job.status}"
        )

    # Path to crop data JSON file
    output_dir = os.path.join(settings.COMPLETED_DIR, str(job.id))
    edited_crop_data_path = os.path.join(output_dir, f"{job.id}_crop_data_edited.json")
    original_crop_data_path = os.path.join(output_dir, f"{job.id}_crop_data.json")

    # Source of truth: edited file first, then original
    if os.path.exists(edited_crop_data_path):
        crop_data_path = edited_crop_data_path
    elif os.path.exists(original_crop_data_path):
        crop_data_path = original_crop_data_path
    elif job.status == "completed" and job.result_path:
        # Fallback for completed jobs where files might be moved
        crop_data_path = job.result_path.replace('.mp4', '_crop_data.json')
    else:
        raise HTTPException(
            status_code=404,
            detail="Crop data file not found"
        )

    # Read and return crop data
    try:
        with open(crop_data_path, 'r') as f:
            crop_data = json.load(f)

        return {
            "job_id": str(job_id),
            "crop_data": crop_data.get("crop_data", []),
            "detections": crop_data.get("detections", []),
            "video_info": {
                "width": crop_data.get("width"),
                "height": crop_data.get("height"),
                "fps": crop_data.get("fps"),
                "frame_count": crop_data.get("frame_count")
            }
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error reading crop data: {str(e)}"
        )
