@echo off
REM ReFrame Startup Script (Windows)

echo Starting ReFrame Application...

REM Check if Docker is installed
docker --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Docker is not installed or not in PATH
    echo Please install Docker Desktop from https://www.docker.com/products/docker-desktop
    pause
    exit /b 1
)

REM Check if Docker Compose is installed
docker-compose --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Docker Compose is not installed
    pause
    exit /b 1
)

REM Create .env file if not exists
if not exist ".env" (
    echo Creating .env file from .env.example...
    copy .env.example .env
)

REM Create storage directories
if not exist "storage\uploads" mkdir storage\uploads
if not exist "storage\processing" mkdir storage\processing
if not exist "storage\completed" mkdir storage\completed

REM Start Docker Compose
echo.
echo Starting Docker services...
echo This may take a few minutes on first run...
echo.
docker-compose up --build

REM If Docker Compose exits, pause to see errors
if %errorlevel% neq 0 (
    echo.
    echo ERROR: Docker Compose failed to start
    echo Check the error messages above
    pause
)
