from fastapi import APIRouter, HTTPException, Depends, Response, Request
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from uuid import UUID
from typing import List
import os
import re

from app.database import get_db
from app.models.job import Job, Detection
from app.schemas.job import JobResponse, DetectionResponse
from app.config import settings

router = APIRouter()


@router.get("/{job_id}", response_model=JobResponse)
async def get_job_status(
    job_id: UUID,
    db: Session = Depends(get_db)
):
    """
    Get the status and progress of a processing job.
    """
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    return job


@router.get("/{job_id}/detections", response_model=List[DetectionResponse])
async def get_job_detections(
    job_id: UUID,
    db: Session = Depends(get_db)
):
    """
    Get all detection data for a job (for preview visualization).
    """
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    detections = db.query(Detection).filter(Detection.job_id == job_id).order_by(Detection.frame_number).all()
    return detections


@router.get("/{job_id}/download")
async def download_video(
    job_id: UUID,
    request: Request,
    download: bool = False,
    db: Session = Depends(get_db)
):
    """
    Download or stream the processed video file.
    
    If `download=true`, forces a file download. Otherwise, streams inline.
    Supports range requests for large files.
    """
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if job.status != "completed":
        raise HTTPException(status_code=400, detail="Job not completed yet")

    if not job.result_path or not os.path.exists(job.result_path):
        raise HTTPException(status_code=404, detail="Result file not found")

    output_filename = f"reframe_{job.original_filename}"

    if download:
        return FileResponse(
            job.result_path,
            media_type="video/mp4",
            filename=output_filename,
            content_disposition_type="attachment"
        )

    # Handle Range requests for inline streaming
    file_size = os.stat(job.result_path).st_size
    range_header = request.headers.get("Range")
    
    if range_header:
        # Parse range header
        match = re.search(r'bytes=(\d+)-(\d*)', range_header)
        if match:
            start_byte = int(match.group(1))
            end_byte = match.group(2)
            end_byte = int(end_byte) if end_byte else file_size - 1
            
            # Ensure safe bounds
            start_byte = max(0, start_byte)
            end_byte = min(file_size - 1, end_byte)
            
            def file_iterator(file_path, start, end, chunk_size=8192):
                with open(file_path, 'rb') as f:
                    f.seek(start)
                    remaining = end - start + 1
                    while remaining > 0:
                        chunk = f.read(min(chunk_size, remaining))
                        if not chunk:
                            break
                        remaining -= len(chunk)
                        yield chunk

            headers = {
                'Content-Range': f'bytes {start_byte}-{end_byte}/{file_size}',
                'Accept-Ranges': 'bytes',
                'Content-Length': str(end_byte - start_byte + 1),
                'Content-Type': 'video/mp4',
            }
            
            from fastapi.responses import StreamingResponse
            return StreamingResponse(
                file_iterator(job.result_path, start_byte, end_byte),
                status_code=206,
                headers=headers
            )

    # Fallback to normal response without range
    headers = {
        'Accept-Ranges': 'bytes',
        'Content-Length': str(file_size)
    }
    return FileResponse(
        job.result_path,
        media_type="video/mp4",
        filename=None,
        headers=headers,
        content_disposition_type="inline"
    )


@router.get("/")
async def list_jobs(
    skip: int = 0,
    limit: int = 10,
    status: str = None,
    db: Session = Depends(get_db)
):
    """
    List all jobs with optional filtering.
    """
    query = db.query(Job)

    if status:
        query = query.filter(Job.status == status)

    jobs = query.order_by(Job.created_at.desc()).offset(skip).limit(limit).all()
    total = query.count()

    return {
        "jobs": jobs,
        "total": total,
        "skip": skip,
        "limit": limit
    }
