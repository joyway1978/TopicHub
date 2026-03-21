#!/bin/bash
# Topic Hub Web Service Startup Script

set -e

echo "=================================="
echo "  Topic Hub Web Service"
echo "=================================="

# Check Python version
python_version=$(python --version 2>&1 | awk '{print $2}')
echo "Python version: $python_version"

# Create necessary directories
echo "Creating data directories..."
mkdir -p data/cache data/queue data/cookies

# Check if running in development or production mode
MODE=${MODE:-development}
echo "Running in $MODE mode"

# Initialize database
echo "Initializing database..."
python -c "
from web.backend.app.dependencies import init_dependencies
from web.backend.app.config import get_settings
settings = get_settings()
init_dependencies(settings)
print('Database initialized successfully')
"

# Set default host and port
HOST=${HOST:-0.0.0.0}
PORT=${PORT:-8000}

# Start the service
echo "Starting Topic Hub Web Service on $HOST:$PORT..."
echo ""
echo "API Documentation: http://$HOST:$PORT/docs"
echo "Health Check:      http://$HOST:$PORT/health"
echo ""

if [ "$MODE" = "production" ]; then
    # Production mode with multiple workers
    uvicorn web.backend.app.main:app \
        --host $HOST \
        --port $PORT \
        --workers 2 \
        --log-level info
else
    # Development mode with auto-reload
    uvicorn web.backend.app.main:app \
        --host $HOST \
        --port $PORT \
        --reload \
        --log-level debug
fi
