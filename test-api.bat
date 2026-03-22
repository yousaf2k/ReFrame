@echo off
REM ReFrame API Testing Script

echo ========================================
echo ReFrame API Testing Script
echo ========================================
echo.

REM Set API base URL
set API_URL=http://localhost:8000/api/v1

echo Checking if backend is running...
curl -s %API_URL%/../health >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Backend is not running
    echo Please start the backend first:
    echo   Docker: docker-compose up
    echo   Manual: cd backend ^&^& uvicorn app.main:app --reload
    pause
    exit /b 1
)

echo Backend is running!
echo.

echo ========================================
echo Test 1: Get API Status
echo ========================================
curl -s %API_URL%/../health
echo.
echo.

echo ========================================
echo Test 2: List All Jobs
echo ========================================
curl -s %API_URL%/status/
echo.
echo.

echo ========================================
echo Test 3: Upload a Video
echo ========================================
echo.
echo To test upload, use curl with a video file:
echo.
echo curl -X POST %API_URL%/upload -F "file=@test.mp4"
echo.
echo Or use the web interface at: http://localhost:3000
echo.

echo ========================================
echo Testing Complete!
echo ========================================
echo.
echo API Documentation: http://localhost:8000/docs
echo Frontend: http://localhost:3000
echo.

pause
