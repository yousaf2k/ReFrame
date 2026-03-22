from pydantic_settings import BaseSettings
from pydantic import field_validator
from typing import Optional, List


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "postgresql://reframe:reframe123@localhost:5432/reframe"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # API
    API_V1_PREFIX: str = "/api/v1"
    BACKEND_HOST: str = "localhost"
    BACKEND_PORT: int = 8000

    # Storage
    STORAGE_PATH: str = "./storage"
    UPLOAD_DIR: str = "./storage/uploads"
    PROCESSING_DIR: str = "./storage/processing"
    COMPLETED_DIR: str = "./storage/completed"

    # Celery
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/0"

    # Video Processing
    MAX_VIDEO_SIZE_MB: int = 500
    ALLOWED_VIDEO_EXTENSIONS: str = "mp4,mov,avi,webm,mkv"
    FFMPEG_THREADS: int = 4

    # Detection
    DETECTION_CONFIDENCE_THRESHOLD: float = 0.5
    TRACKING_IOU_THRESHOLD: float = 0.5
    SMOOTHING_PROCESS_NOISE: float = 0.1
    SMOOTHING_MEASUREMENT_NOISE: float = 0.1

    # YOLOv8 Models
    FACE_MODEL_PATH: Optional[str] = None
    PERSON_MODEL_PATH: Optional[str] = None
    POSE_MODEL_PATH: Optional[str] = None

    @field_validator('ALLOWED_VIDEO_EXTENSIONS')
    @classmethod
    def parse_extensions(cls, v: str) -> List[str]:
        if isinstance(v, str):
            return [ext.strip() for ext in v.split(',')]
        return v

    @property
    def allowed_extensions_list(self) -> List[str]:
        if isinstance(self.ALLOWED_VIDEO_EXTENSIONS, str):
            return [ext.strip() for ext in self.ALLOWED_VIDEO_EXTENSIONS.split(',')]
        return self.ALLOWED_VIDEO_EXTENSIONS

    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"  # Ignore extra fields from .env


settings = Settings()
