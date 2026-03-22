# ReFrame Setup Guide

## Prerequisites

- Docker and Docker Compose
- Git
- (Optional) Node.js 18+ and Python 3.11+ for local development without Docker

## Quick Start with Docker

### 1. Clone and Setup

```bash
# Navigate to project
cd C:\AI\ReFrame

# Copy environment files
copy .env.example .env

# Build and start all services
docker-compose up --build
```

### 2. Access the Application

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Documentation: http://localhost:8000/docs
- PostgreSQL: localhost:5432
- Redis: localhost:6379

## Local Development (Without Docker)

### Backend Setup

```bash
# Navigate to backend
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment (Windows)
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy .env file
copy .env.example .env

# Start PostgreSQL and Redis (use Docker or install locally)
docker run -d -p 5432:5432 -e POSTGRES_PASSWORD=reframe123 -e POSTGRES_USER=reframe -e POSTGRES_DB=reframe postgres:16-alpine
docker run -d -p 6379:6379 redis:7-alpine

# Run migrations (if using Alembic)
# alembic upgrade head

# Start FastAPI server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Start Celery Worker (Separate Terminal)

```bash
cd backend

# Activate virtual environment
venv\Scripts\activate

# Start Celery worker
celery -A app.workers.celery_worker worker --loglevel=info --concurrency=2
```

### Frontend Setup

```bash
# Navigate to frontend
cd frontend

# Install dependencies
npm install

# Copy environment file
copy .env.local.example .env.local

# Start development server
npm run dev
```

## Project Structure

```
ReFrame/
├── backend/                    # Python FastAPI backend
│   ├── app/
│   │   ├── api/routes/        # API endpoints
│   │   ├── services/          # Business logic
│   │   │   ├── detection_service.py    # YOLOv8 detection
│   │   │   ├── tracking_service.py     # Object tracking
│   │   │   ├── smoothing_service.py    # Kalman filter
│   │   │   └── video_processor.py      # Main orchestration
│   │   ├── workers/           # Celery tasks
│   │   ├── models/            # SQLAlchemy models
│   │   └── main.py            # FastAPI app
│   └── requirements.txt
│
├── frontend/                   # Next.js frontend
│   ├── src/
│   │   ├── app/               # Next.js 14 app directory
│   │   ├── components/        # React components
│   │   ├── lib/               # API client and stores
│   │   └── types/             # TypeScript types
│   └── package.json
│
├── storage/                    # Local file storage
│   ├── uploads/
│   ├── processing/
│   └── completed/
│
├── docker-compose.yml
└── README.md
```

## Configuration

### Environment Variables

#### Backend (.env)
- `DATABASE_URL`: PostgreSQL connection string
- `REDIS_URL`: Redis connection string
- `STORAGE_PATH`: Path to storage directory
- `MAX_VIDEO_SIZE_MB`: Maximum upload size (default: 500)
- `DETECTION_CONFIDENCE_THRESHOLD`: YOLOv8 confidence threshold (0-1)

#### Frontend (.env.local)
- `NEXT_PUBLIC_API_URL`: Backend API URL

## Development Workflow

### 1. Upload a Video
- Drag and drop a video file (MP4, MOV, AVI, WebM, MKV)
- Max size: 500MB
- Video is uploaded to backend and stored in `storage/uploads/`

### 2. Preview Detection
- See the video in the browser
- Crop region overlay shows predicted 9:16 framing
- Face/person detection visualization (future enhancement with face-api.js)

### 3. Process Video
- Click "Start Processing" to begin
- Backend runs YOLOv8 detection on video frames
- Tracks subjects across frames
- Applies Kalman filtering for smooth camera movements
- Encodes video with FFmpeg to 9:16 vertical format

### 4. Download Result
- When processing completes, download button appears
- Output video is saved in `storage/completed/{job_id}/`

## API Endpoints

### Upload
```bash
POST /api/v1/upload
Content-Type: multipart/form-data

curl -X POST http://localhost:8000/api/v1/upload \
  -F "file=@video.mp4"
```

### Start Processing
```bash
GET /api/v1/process/{job_id}

curl http://localhost:8000/api/v1/process/{job_id}
```

### Check Status
```bash
GET /api/v1/status/{job_id}

curl http://localhost:8000/api/v1/status/{job_id}
```

### Download
```bash
GET /api/v1/status/{job_id}/download

curl -O http://localhost:8000/api/v1/status/{job_id}/download
```

## Troubleshooting

### Docker Issues

**Containers not starting:**
```bash
# Rebuild containers
docker-compose down
docker-compose up --build

# Check logs
docker-compose logs backend
docker-compose logs frontend
```

**Database connection errors:**
```bash
# Restart PostgreSQL container
docker-compose restart postgres

# Check if database is ready
docker-compose exec postgres pg_isready -U reframe
```

### Backend Issues

**YOLOv8 model download fails:**
```python
# Models will download automatically on first run
# Ensure you have internet connection
# Check backend/logs for download progress
```

**FFmpeg not found:**
```bash
# Install FFmpeg system-wide
# Windows: choco install ffmpeg
# Or use Docker which includes FFmpeg
```

### Frontend Issues

**API connection errors:**
- Ensure backend is running on port 8000
- Check `NEXT_PUBLIC_API_URL` in `.env.local`
- Check browser console for CORS errors

## Production Deployment

### AWS (Recommended)

1. **Backend (Elastic Beanstalk or ECS)**
   - Upload Docker image to ECR
   - Set environment variables
   - Configure RDS PostgreSQL
   - Configure ElastiCache Redis

2. **Frontend (Vercel or Netlify)**
   - Connect to Git repository
   - Set `NEXT_PUBLIC_API_URL` to production backend URL

3. **Storage (S3)**
   - Create S3 bucket for video storage
   - Update backend config to use S3 paths
   - Configure CloudFront CDN for downloads

### Docker Swarm / Kubernetes

Use the provided `docker-compose.yml` as a base for orchestration.

## Performance Tuning

### Backend
- Increase Celery worker concurrency based on CPU cores
- Use GPU for YOLOv8 detection (requires PyTorch with CUDA)
- Optimize FFmpeg encoding settings

### Frontend
- Enable Next.js production build
- Configure CDN for static assets
- Implement video streaming for previews

## Security Considerations

- Validate all file uploads on backend
- Sanitize filenames
- Rate limit upload endpoints
- Use signed URLs for S3 downloads (production)
- Clean up old jobs with cron task

## License

MIT License - See LICENSE file for details
