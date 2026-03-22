# ReFrame Development Guide

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                         Frontend (Next.js)                      │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │ VideoUploader│  │ VideoPreview │  │   ProgressBar        │  │
│  └──────┬───────┘  └──────┬───────┘  └──────────────────────┘  │
│         │                 │                                        │
│         └─────────────────┴────────────┐                         │
│                   Zustand Store        │                         │
│         (State Management + API Calls) │                         │
└────────────────────┬───────────────────┘───────────────────────┘
                     │ HTTP/REST API
                     ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Backend (FastAPI)                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │  Upload API  │  │ Process API  │  │   Status API         │  │
│  └──────┬───────┘  └──────┬───────┘  └──────────────────────┘  │
│         │                 │                                        │
│         └─────────────────┴────────────┐                         │
│              Celery Task Queue          │                         │
└────────────────────┬───────────────────┴───────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Video Processing Pipeline                    │
│                                                                  │
│  1. Detection Service (YOLOv8)                                  │
│     ├─ Face/Person Detection                                    │
│     └─ Fallback Chain (Person → Pose → Center)                  │
│                                                                  │
│  2. Tracking Service (ByteTrack)                                │
│     └─ Maintain Subject ID Across Frames                        │
│                                                                  │
│  3. Smoothing Service (Kalman Filter)                           │
│     └─ Prevent Jittery Camera Movements                         │
│                                                                  │
│  4. Video Processor (FFmpeg)                                    │
│     └─ Encode to 9:16 with Dynamic Cropping                     │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Storage Layer                              │
│  ┌──────────┐  ┌──────────────┐  ┌──────────────────────────┐  │
│  │ uploads/ │  │ processing/  │  │      completed/          │  │
│  └──────────┘  └──────────────┘  └──────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

## Key Services Explained

### Detection Service (`detection_service.py`)

**Purpose:** Identify subjects in video frames using YOLOv8.

**Fallback Chain:**
1. **Person Detection** - Primary method using YOLOv8n (COCO class 0)
2. **Pose Detection** - For unusual positions using keypoints
3. **Center Crop** - Fallback if no subject detected

**Key Methods:**
```python
detect_with_fallback(frame) -> BoundingBox  # Main detection method
detect_person(frame) -> Optional[BoundingBox]
detect_pose(frame) -> Optional[BoundingBox]
calculate_crop_region(bbox, frame_width, frame_height) -> (x, y, w, h)
```

**Configuration:**
- `DETECTION_CONFIDENCE_THRESHOLD`: Minimum confidence for detections (0.5)
- Model: `yolov8n.pt` (downloads on first run)

### Tracking Service (`tracking_service.py`)

**Purpose:** Maintain consistent subject ID across video frames.

**Algorithm:** IoU (Intersection over Union) matching

**Key Concepts:**
- Each detected object gets a `track_id`
- Tracks persist even when detection is temporarily lost
- Returns largest/closest track as "primary subject"

**Key Methods:**
```python
update(detections) -> List[Dict]  # Match detections to existing tracks
get_primary_track() -> Track      # Get main subject to follow
```

**Future Enhancement:** Integrate ByteTrack for better occlusion handling.

### Smoothing Service (`smoothing_service.py`)

**Purpose:** Prevent jittery camera movements using Kalman filtering.

**How It Works:**
1. **State Vector:** `[x, y, vx, vy]` (position + velocity)
2. **Prediction:** Model predicts next position based on velocity
3. **Correction:** Measurement (detection) corrects prediction
4. **Output:** Smoothed position that follows but doesn't jitter

**Key Methods:**
```python
smooth(x, y) -> (smoothed_x, smoothed_y)  # Apply Kalman filter
get_velocity() -> (vx, vy)                # Get current velocity
```

**Adaptive Smoothing:** Automatically adjusts based on motion speed.

### Video Processor (`video_processor.py`)

**Purpose:** Orchestrate the entire pipeline.

**Pipeline Flow:**
```python
1. open_video()                    # Load video with OpenCV
2. detect_frames(sample_rate=5)    # Detect every Nth frame
3. track_and_smooth()              # Apply tracking + smoothing
4. interpolate_crop_data()         # Fill in intermediate frames
5. process_video_ffmpeg()          # Encode with FFmpeg
```

**Progress Callbacks:**
- 0-50%: Detection
- 50-70%: Tracking
- 70-100%: Encoding

## Frontend State Management

### Video Store (`video-store.ts`)

**Zustand Store Structure:**
```typescript
{
  currentJob: Job | null,
  uploadedVideo: VideoFile | null,
  uploadProgress: number,
  error: string | null,
  isProcessing: boolean,

  // Actions
  uploadVideo(file: File) -> Promise<void>,
  startProcessing(jobId: string) -> Promise<void>,
  pollStatus(jobId: string) -> Promise<void>,
  cancelJob(jobId: string) -> Promise<void>,
  reset() -> void
}
```

**Upload Flow:**
1. User drops file → `uploadVideo()` called
2. Create preview URL with `URL.createObjectURL()`
3. Upload to backend with progress tracking
4. Create job record in database
5. Update store with job details

**Processing Flow:**
1. User clicks "Start Processing"
2. Call `startProcessing(jobId)` → Triggers Celery task
3. `pollStatus()` polls every 1 second
4. Store updates `currentJob` with progress
5. `ProgressBar` component re-renders with new progress

## API Design

### RESTful Endpoints

| Method | Endpoint | Description | Returns |
|--------|----------|-------------|---------|
| POST | `/api/v1/upload` | Upload video | Job object |
| GET | `/api/v1/process/{id}` | Start processing | Job + task_id |
| GET | `/api/v1/status/{id}` | Get job status | Job object |
| GET | `/api/v1/status/{id}/detections` | Get detection data | Detection[] |
| GET | `/api/v1/status/{id}/download` | Download result | Video file |
| POST | `/api/v1/process/{id}/cancel` | Cancel job | Confirmation |

### Job Status Flow

```
pending → processing → completed
                     ↘ failed
```

**Processing Stages:**
1. `queued` - Job queued in Celery
2. `detecting` - YOLOv8 running on frames
3. `tracking` - Object tracking across frames
4. `encoding` - FFmpeg encoding output
5. `completed` - Ready for download

## Database Schema

### Jobs Table
```sql
id              UUID PRIMARY KEY
original_filename VARCHAR(255)
file_path       VARCHAR(500)
status          VARCHAR(50)  -- pending, processing, completed, failed
progress        INTEGER DEFAULT 0
current_stage   VARCHAR(100)
result_path     VARCHAR(500)
error_message   TEXT
created_at      TIMESTAMP
completed_at    TIMESTAMP
```

### Detections Table
```sql
id              UUID PRIMARY KEY
job_id          UUID REFERENCES jobs(id)
frame_number    INTEGER
bbox_x          FLOAT
bbox_y          FLOAT
bbox_width      FLOAT
bbox_height     FLOAT
confidence      FLOAT
detection_type  VARCHAR(50)  -- face, person, pose, center
track_id        INTEGER
smoothed_x      FLOAT
smoothed_y      FLOAT
```

## Development Tasks

### Frontend Tasks
- [ ] Integrate face-api.js for browser-based preview
- [ ] Add frame-by-frame scrubbing in preview
- [ ] Show detection boxes on preview
- [ ] Visualize crop path over time
- [ ] Add configuration options (detection method, crop ratio)

### Backend Tasks
- [ ] Store detection results in database
- [ ] Implement proper ByteTrack integration
- [ ] Add S3 upload support for production
- [ ] Implement cleanup cron job
- [ ] Add video quality settings

### Performance Tasks
- [ ] GPU acceleration for YOLOv8
- [ ] Multi-threaded FFmpeg encoding
- [ ] Redis caching for repeated jobs
- [ ] Optimize frame sampling rate

## Testing

### Unit Tests
```bash
# Backend
cd backend
pytest tests/

# Frontend
cd frontend
npm test
```

### Integration Tests
```bash
# Upload test video
curl -X POST http://localhost:8000/api/v1/upload \
  -F "file=@test.mp4"

# Process job
curl http://localhost:8000/api/v1/process/{job_id}

# Check status
curl http://localhost:8000/api/v1/status/{job_id}
```

### Test Videos
1. **Single person, static camera** (talking head)
2. **Single person, moving** (walking around)
3. **Multiple people** (auto-track largest)
4. **Fast motion** (sports, dancing)
5. **Side profiles**
6. **Occluded faces** (face hidden temporarily)

## Debugging

### Backend Logs
```bash
# Docker Compose
docker-compose logs -f backend

# Celery Worker
docker-compose logs -f celery-worker

# Specific service
docker-compose logs -f postgres
```

### Frontend Debugging
- Browser DevTools Console
- React DevTools Extension
- Network tab for API calls

### Common Issues

**Issue:** YOLOv8 model download fails
**Solution:** Check internet connection, model downloads from ultralytics CDN

**Issue:** FFmpeg encoding fails
**Solution:** Ensure FFmpeg is installed (`ffmpeg -version`)

**Issue:** Database connection errors
**Solution:** Check PostgreSQL is running, verify DATABASE_URL

**Issue:** High memory usage
**Solution:** Reduce sample rate in `detect_frames()`, increase Celery worker restart frequency

## Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

## License

MIT License - See LICENSE file for details.
