from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.database import engine, Base
from app.api.routes import upload, process, status, crop_data, detect

# Create database tables
Base.metadata.create_all(bind=engine)

# Initialize FastAPI app
app = FastAPI(
    title="ReFrame API",
    description="Auto-Frame Video Application - Convert 16:9 to 9:16 with AI subject tracking",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)

# Include routers
app.include_router(upload.router, prefix=f"{settings.API_V1_PREFIX}/upload", tags=["upload"])
app.include_router(process.router, prefix=f"{settings.API_V1_PREFIX}/process", tags=["process"])
app.include_router(status.router, prefix=f"{settings.API_V1_PREFIX}/status", tags=["status"])
app.include_router(crop_data.router, prefix=f"{settings.API_V1_PREFIX}/crop-data", tags=["crop-data"])
app.include_router(detect.router, prefix=f"{settings.API_V1_PREFIX}/detect", tags=["detect"])


@app.get("/")
async def root():
    return {
        "message": "ReFrame API - Auto-Frame Video Application",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
