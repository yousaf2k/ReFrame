# ReFrame - Auto-Frame Video Application

Automatically convert 16:9 horizontal videos to 9:16 vertical format while tracking and keeping the main subject in focus. Similar to CapCut's "Auto Frame" or OpusClip.

## Features

- **AI-Powered Subject Detection**: Uses YOLOv8 to detect faces, people, and poses
- **Automatic Tracking**: Keeps subjects in frame throughout the video
- **Smooth Camera Movements**: Kalman filtering prevents jittery pans
- **Real-time Preview**: Browser-based preview with face-api.js
- **Async Processing**: Background job queue for large videos
- **Multiple Format Support**: MP4, MOV, AVI, WebM

## Tech Stack

### Backend
- FastAPI - Async web framework
- YOLOv8 - Object detection
- OpenCV - Video processing
- FFmpeg - Video encoding
- Celery + Redis - Background jobs
- PostgreSQL - Database

### Frontend
- Next.js 14 - React framework
- TypeScript - Type safety
- TailwindCSS - Styling
- Zustand - State management
- face-api.js - Client-side detection

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Node.js 18+ (for local development without Docker)

### Local Development

1. Clone the repository:
```bash
git clone <repo-url>
cd ReFrame
```

2. Create environment file:
```bash
cp .env.example .env
```

3. Start all services:
```bash
docker-compose up
```

4. Open your browser:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

## Project Structure

```
ReFrame/
├── frontend/           # Next.js application
├── backend/            # Python FastAPI backend
├── storage/            # Local video storage
├── docker-compose.yml  # Service orchestration
└── README.md
```

## Usage

1. **Upload**: Drag and drop a horizontal video (16:9)
2. **Preview**: See the detected subject and predicted crop path
3. **Process**: Start processing to generate 9:16 vertical video
4. **Download**: Get the reframed video ready for TikTok, Reels, or Shorts

## API Endpoints

- `POST /api/v1/upload` - Upload video
- `GET /api/v1/process/{job_id}` - Start processing
- `GET /api/v1/status/{job_id}` - Get job status
- `GET /api/v1/download/{job_id}` - Download result

## License

MIT
