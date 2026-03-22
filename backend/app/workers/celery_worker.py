from celery import Celery
from app.config import settings
import os
import json

# Create Celery app
celery_app = Celery(
    "reframe_worker",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND
)

# Celery configuration
celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=3600,  # 1 hour max per task
    task_soft_time_limit=3300,  # Soft limit at 55 minutes
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=10  # Restart worker after 10 tasks
)


@celery_app.task(name="process_video_task", bind=True)
def process_video_task(self, job_id: str):
    """
    Process a video job in the background.

    This Celery task:
    1. Updates job status to "processing"
    2. Runs detection, tracking, smoothing
    3. Processes video with FFmpeg
    4. Updates job status to "completed" or "failed"

    Args:
        job_id: UUID of the job to process

    Returns:
        Dict with job status and result path
    """
    from app.database import SessionLocal
    from app.models.job import Job
    from app.services.video_processor import process_video
    from app.config import settings
    from uuid import UUID

    db = SessionLocal()

    def update_progress(progress: int, stage: str):
        """Update job progress in database."""
        nonlocal db
        try:
            job = db.query(Job).filter(Job.id == UUID(job_id)).first()
            if job:
                job.progress = progress
                job.current_stage = stage
                db.commit()
        except Exception as e:
            print(f"Error updating progress: {e}")

    try:
        # Get job from database
        job = db.query(Job).filter(Job.id == UUID(job_id)).first()
        if not job:
            return {"status": "error", "message": "Job not found"}

        # Check if file exists
        if not os.path.exists(job.file_path):
            job.status = "failed"
            job.error_message = "Input file not found"
            db.commit()
            return {"status": "error", "message": "Input file not found"}

        # Update job status
        job.status = "processing"
        job.current_stage = "initializing"
        job.progress = 0
        db.commit()

        # Create output directory
        output_dir = os.path.join(settings.COMPLETED_DIR, str(job.id))
        os.makedirs(output_dir, exist_ok=True)

        # Generate output filename
        input_ext = job.file_path.split('.')[-1]
        output_filename = f"reframe_{job.original_filename}"
        output_path = os.path.join(output_dir, output_filename)

        # Check for edited crop data (user may have edited crop regions)
        crop_data = None
        edited_crop_data_path = os.path.join(output_dir, f"{job.id}_crop_data_edited.json")
        original_crop_data_path = os.path.join(output_dir, f"{job.id}_crop_data.json")

        # Try to load edited crop data first
        if os.path.exists(edited_crop_data_path):
            try:
                with open(edited_crop_data_path, 'r') as f:
                    edited_data = json.load(f)
                    crop_data = edited_data.get('crop_data')
                    if crop_data:
                        update_progress(0, "Using edited crop data")
                        print(f"Using edited crop data with {len(crop_data)} frames")
            except Exception as e:
                print(f"Error loading edited crop data: {e}")

        # If no edited data, try to load original crop data
        if not crop_data and os.path.exists(original_crop_data_path):
            try:
                with open(original_crop_data_path, 'r') as f:
                    original_data = json.load(f)
                    crop_data = original_data.get('crop_data')
                    if crop_data:
                        update_progress(0, "Using detected crop data")
                        print(f"Using detected crop data with {len(crop_data)} frames")
            except Exception as e:
                print(f"Error loading original crop data: {e}")

        # Process video (with or without pre-computed crop data)
        success, result = process_video(
            job_id=UUID(job_id),
            video_path=job.file_path,
            output_path=output_path,
            progress_callback=update_progress,
            crop_data=crop_data
        )

        if success:
            # Update job as completed
            job.status = "completed"
            job.result_path = result
            job.progress = 100
            job.current_stage = "completed"
            from datetime import datetime
            job.completed_at = datetime.utcnow()
            
            # Cleanup: Delete original input video to save space
            try:
                if job.file_path and os.path.exists(job.file_path):
                    # Ensure we don't delete the output if they are somehow the same
                    if os.path.abspath(job.file_path) != os.path.abspath(result):
                        print(f"Cleaning up input video: {job.file_path}")
                        os.remove(job.file_path)
                        job.file_path = "" # Mark as deleted in DB
            except Exception as cleanup_err:
                print(f"Warning: Failed to cleanup input video {job.file_path}: {cleanup_err}")

            db.commit()

            return {
                "status": "completed",
                "job_id": job_id,
                "result_path": result
            }
        else:
            # Update job as failed
            job.status = "failed"
            job.error_message = result
            job.current_stage = "failed"
            db.commit()

            return {
                "status": "failed",
                "job_id": job_id,
                "error": result
            }

    except Exception as e:
        # Update job as failed
        try:
            job = db.query(Job).filter(Job.id == UUID(job_id)).first()
            if job:
                job.status = "failed"
                job.error_message = str(e)
                job.current_stage = "failed"
                db.commit()
        except Exception:
            pass

        return {
            "status": "error",
            "job_id": job_id,
            "error": str(e)
        }

    finally:
        db.close()


@celery_app.task(name="detect_video_task", bind=True)
def detect_video_task(self, job_id: str):
    """
    Run YOLOv8 detection and tracking in the background.
    """
    from app.database import SessionLocal
    from app.models.job import Job
    from app.services.video_processor import VideoProcessor
    from app.config import settings
    from uuid import UUID
    import os

    db = SessionLocal()

    def update_progress(progress: int, stage: str):
        """Update job progress in database."""
        nonlocal db
        try:
            job = db.query(Job).filter(Job.id == UUID(job_id)).first()
            if job:
                job.progress = progress
                job.current_stage = stage
                db.commit()
        except Exception as e:
            print(f"Error updating progress: {e}")

    try:
        # Get job from database
        job = db.query(Job).filter(Job.id == UUID(job_id)).first()
        if not job:
            return {"status": "error", "message": "Job not found"}

        # Update job status
        job.status = "detecting"
        job.current_stage = "initializing"
        job.progress = 0
        db.commit()

        # Create output directory for crop data
        output_dir = os.path.join(settings.COMPLETED_DIR, str(job.id))
        os.makedirs(output_dir, exist_ok=True)

        # Initialize processor
        processor = VideoProcessor(
            job_id=UUID(job_id),
            video_path=job.file_path,
            output_path=os.path.join(output_dir, "temp.mp4"),
            progress_callback=update_progress
        )

        # Open video and run detection
        if not processor.open_video():
            raise Exception("Failed to open video")

        # Detect frames
        processor.detect_frames(sample_rate=5)

        # Apply tracking and smoothing
        processor.track_and_smooth()

        processor.close_video()

        # Save crop data
        crop_data_path = os.path.join(output_dir, f"{job.id}_crop_data.json")
        processor.save_crop_data(crop_data_path)

        # Update job status
        job.status = "detected"
        job.current_stage = "detected"
        job.progress = 100
        db.commit()

        return {
            "status": "detected",
            "job_id": job_id,
            "crop_data_path": crop_data_path
        }

    except Exception as e:
        try:
            job = db.query(Job).filter(Job.id == UUID(job_id)).first()
            if job:
                job.status = "failed"
                job.error_message = str(e)
                job.current_stage = "failed"
                db.commit()
        except Exception:
            pass

        return {
            "status": "error",
            "job_id": job_id,
            "error": str(e)
        }
    finally:
        db.close()

@celery_app.task(name="cleanup_old_jobs")
def cleanup_old_jobs(days: int = 7):
    """
    Clean up old completed jobs.

    Args:
        days: Delete jobs older than this many days
    """
    from app.database import SessionLocal
    from app.models.job import Job
    from datetime import datetime, timedelta
    import shutil

    db = SessionLocal()

    try:
        cutoff_date = datetime.utcnow() - timedelta(days=days)

        # Find old completed jobs
        old_jobs = db.query(Job).filter(
            Job.status == "completed",
            Job.created_at < cutoff_date
        ).all()

        deleted_count = 0

        for job in old_jobs:
            # Delete files
            try:
                if job.file_path and os.path.exists(job.file_path):
                    os.remove(job.file_path)

                if job.result_path and os.path.exists(job.result_path):
                    # Remove entire output directory
                    output_dir = os.path.dirname(job.result_path)
                    if os.path.exists(output_dir):
                        shutil.rmtree(output_dir)

                deleted_count += 1
            except Exception as e:
                print(f"Error deleting files for job {job.id}: {e}")

        # Delete database records
        for job in old_jobs:
            db.delete(job)

        db.commit()

        return {
            "status": "completed",
            "deleted_count": deleted_count
        }

    except Exception as e:
        db.rollback()
        return {
            "status": "error",
            "error": str(e)
        }

    finally:
        db.close()
