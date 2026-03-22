from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, Form
from sqlalchemy.orm import Session
from typing import Optional
import os
import uuid
from datetime import datetime
import aiofiles

from app.database import get_db
from app.models.job import Job
from app.schemas.job import JobResponse
from app.config import settings

router = APIRouter()


async def validate_video_file(file: UploadFile) -> None:
    """Validate uploaded video file."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")

    # Check file extension
    file_ext = file.filename.split(".")[-1].lower()
    if file_ext not in settings.allowed_extensions_list:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed: {', '.join(settings.allowed_extensions_list)}"
        )

    # Check file size (will be checked during upload)
    # Note: Size validation happens during read


@router.post("", response_model=JobResponse)
async def upload_video(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    Upload a video file for processing.

    - **file**: Video file (mp4, mov, avi, webm, mkv)
    - **max_size**: 500MB
    """
    await validate_video_file(file)

    # Generate unique job ID and file paths
    job_id = uuid.uuid4()
    file_ext = file.filename.split(".")[-1].lower()
    safe_filename = f"{job_id}.{file_ext}"
    file_path = os.path.join(settings.UPLOAD_DIR, safe_filename)

    # Ensure upload directory exists
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

    # Save file to disk
    file_size = 0
    try:
        async with aiofiles.open(file_path, "wb") as f:
            while content := await file.read(1024 * 1024):  # Read in 1MB chunks
                await f.write(content)
                file_size += len(content)

                # Check file size limit
                max_size_bytes = settings.MAX_VIDEO_SIZE_MB * 1024 * 1024
                if file_size > max_size_bytes:
                    # Delete partial file
                    await f.close()
                    if os.path.exists(file_path):
                        os.remove(file_path)
                    raise HTTPException(
                        status_code=413,
                        detail=f"File too large. Maximum size: {settings.MAX_VIDEO_SIZE_MB}MB"
                    )

    except Exception as e:
        # Clean up file if upload failed
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

    # Create job record in database
    job = Job(
        id=job_id,
        original_filename=file.filename,
        file_path=file_path,
        status="pending",
        progress=0
    )

    db.add(job)
    db.commit()
    db.refresh(job)

    return job


@router.get("/presigned")
async def get_upload_presigned():
    """
    Get presigned URL for direct upload (for S3 integration in production).

    Currently returns a placeholder for future S3 integration.
    """
    return {
        "message": "Direct S3 upload not yet implemented. Use multipart/form-data upload.",
        "upload_endpoint": f"{settings.API_V1_PREFIX}/upload"
    }
