# Topic Hub Web Backend

FastAPI-based RESTful API for Topic Hub.

## Features

- RESTful API for topics, platforms, and statistics
- APScheduler for background task processing
- SQLite-based task queue for async operations
- File-based caching for improved performance
- Auto-discovery of platform spiders

## Project Structure

```
web/backend/app/
├── __init__.py
├── main.py              # FastAPI entry point
├── config.py            # Configuration management
├── dependencies.py      # Dependency injection
├── scheduler.py         # APScheduler configuration
├── schemas.py           # Pydantic request/response models
├── api/
│   ├── __init__.py
│   └── v1/
│       ├── __init__.py
│       ├── topics.py    # Topics API endpoints
│       ├── platforms.py # Platforms API endpoints
│       └── stats.py     # Statistics API endpoints
└── services/
    ├── __init__.py
    └── fetcher.py       # Fetch service for platform scraping
```

## API Endpoints

### Topics
- `GET /api/v1/topics/` - List topics with pagination and filtering
- `GET /api/v1/topics/{topic_id}` - Get topic details
- `GET /api/v1/topics/{topic_id}/history` - Get topic history
- `GET /api/v1/topics/search/{query}` - Search topics
- `GET /api/v1/topics/stats/trending` - Get trending topics

### Platforms
- `GET /api/v1/platforms/` - List all platforms
- `GET /api/v1/platforms/discovered` - List discovered spider platforms
- `GET /api/v1/platforms/{name}` - Get platform details
- `GET /api/v1/platforms/{name}/topics` - Get platform topics
- `GET /api/v1/platforms/{name}/stats` - Get platform statistics
- `POST /api/v1/platforms/{name}/fetch` - Trigger manual fetch
- `POST /api/v1/platforms/fetch-all` - Trigger fetch for all platforms

### Statistics
- `GET /api/v1/stats/summary` - Overall statistics summary
- `GET /api/v1/stats/queue` - Queue statistics
- `GET /api/v1/stats/platforms` - Platform statistics
- `GET /api/v1/stats/timeline` - Topic count timeline
- `GET /api/v1/stats/categories` - Category distribution
- `GET /api/v1/stats/hot-topics` - Hottest topics

## Running the Server

```bash
# Install dependencies
pip install -r requirements.txt

# Run development server
uvicorn web.backend.app.main:app --reload --host 0.0.0.0 --port 8000

# Run production server
uvicorn web.backend.app.main:app --host 0.0.0.0 --port 8000
```

## Configuration

Configuration is managed via environment variables or `.env` file:

```env
DATABASE_URL=sqlite:///data/topic_hub.db
QUEUE_URL=sqlite:///data/queue/task_queue.db
CACHE_DIR=data/cache
CACHE_TTL=300
SCHEDULER_ENABLED=true
FETCH_INTERVAL_MINUTES=5
QUEUE_PROCESS_INTERVAL_SECONDS=30
CLEANUP_CRON_HOUR=2
CLEANUP_CRON_MINUTE=0
DATA_RETENTION_DAYS=30
QUEUE_RETENTION_DAYS=7
```

## Testing

```bash
# Run web backend tests
python -m pytest tests/web/ -v

# Run all tests
python -m pytest tests/ -v -m "not integration"
```

## Scheduled Jobs

The scheduler runs the following jobs:

1. **fetch_all** (every 5 minutes) - Queue fetch tasks for all active platforms
2. **process_queue** (every 30 seconds) - Process pending tasks in queue
3. **cleanup** (daily at 2:00 AM) - Clean up old data and cache
4. **requeue_stuck** (every 10 minutes) - Requeue stuck processing tasks
