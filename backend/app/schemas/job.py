from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from uuid import UUID


class JobCreate(BaseModel):
    original_filename: str
    file_path: str


class JobResponse(BaseModel):
    id: UUID
    original_filename: str
    status: str
    progress: int
    current_stage: Optional[str]
    result_path: Optional[str]
    error_message: Optional[str]
    created_at: datetime
    completed_at: Optional[datetime]

    class Config:
        from_attributes = True


class DetectionResponse(BaseModel):
    id: UUID
    frame_number: int
    bbox_x: float
    bbox_y: float
    bbox_width: float
    bbox_height: float
    confidence: float
    detection_type: str
    track_id: Optional[int]
    smoothed_x: Optional[float]
    smoothed_y: Optional[float]

    class Config:
        from_attributes = True
