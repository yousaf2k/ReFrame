#!/bin/bash
# ReFrame Startup Script (Linux/Mac)

echo "Starting ReFrame Application..."

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "ERROR: Docker is not installed"
    echo "Please install Docker from https://www.docker.com/products/docker-desktop"
    exit 1
fi

# Check if Docker Compose is installed
if ! command -v docker-compose &> /dev/null; then
    echo "ERROR: Docker Compose is not installed"
    exit 1
fi

# Create .env file if not exists
if [ ! -f ".env" ]; then
    echo "Creating .env file from .env.example..."
    cp .env.example .env
fi

# Create storage directories
mkdir -p storage/uploads storage/processing storage/completed

# Start Docker Compose
echo ""
echo "Starting Docker services..."
echo "This may take a few minutes on first run..."
echo ""
docker-compose up --build
