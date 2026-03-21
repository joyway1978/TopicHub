#!/bin/bash
# Topic Hub Web Service Startup Script
# Usage: ./start.sh [start|stop|restart|status]

set -e

# Default command
CMD=${1:-start}

# Configuration
HOST=${HOST:-0.0.0.0}
PORT=${PORT:-8000}
MODE=${MODE:-development}
PID_FILE="/tmp/topic_hub.pid"

check_status() {
    if [ -f "$PID_FILE" ]; then
        PID=$(cat "$PID_FILE" 2>/dev/null)
        if [ -n "$PID" ] && kill -0 "$PID" 2>/dev/null; then
            return 0  # Running
        fi
    fi
    # Also check for uvicorn processes
    if pgrep -f "uvicorn web.backend.app.main" > /dev/null 2>&1; then
        return 0  # Running
    fi
    return 1  # Not running
}

get_pid() {
    if [ -f "$PID_FILE" ]; then
        cat "$PID_FILE" 2>/dev/null
    else
        pgrep -f "uvicorn web.backend.app.main" | head -1
    fi
}

start_service() {
    if check_status; then
        echo "⚠️  Topic Hub 已经在运行中 (PID: $(get_pid))"
        echo "   访问: http://$HOST:$PORT"
        exit 1
    fi

    echo "=================================="
    echo "  Topic Hub Web Service"
    echo "=================================="

    # Check Python version
    python_version=$(python --version 2>&1 | awk '{print $2}')
    echo "Python version: $python_version"

    # Create necessary directories
    echo "Creating data directories..."
    mkdir -p data/cache data/queue data/cookies

    echo "Running in $MODE mode"

    # Initialize database
    echo "Initializing database..."
    python -c "
from web.backend.app.dependencies import init_dependencies
from web.backend.app.config import get_settings
settings = get_settings()
init_dependencies(settings)
print('Database initialized successfully')
" || {
        echo "❌ 数据库初始化失败"
        exit 1
    }

    # Start the service
    echo "Starting Topic Hub Web Service on $HOST:$PORT..."
    echo ""
    echo "API Documentation: http://$HOST:$PORT/docs"
    echo "Health Check:      http://$HOST:$PORT/health"
    echo ""

    if [ "$MODE" = "production" ]; then
        uvicorn web.backend.app.main:app \
            --host $HOST \
            --port $PORT \
            --workers 2 \
            --log-level info &
    else
        uvicorn web.backend.app.main:app \
            --host $HOST \
            --port $PORT \
            --reload \
            --log-level debug &
    fi

    PID=$!
    echo $PID > "$PID_FILE"

    # Wait a moment to check if it started successfully
    sleep 2
    if kill -0 $PID 2>/dev/null; then
        echo "✅ Topic Hub 启动成功 (PID: $PID)"
        echo "   访问: http://$HOST:$PORT"
    else
        echo "❌ 启动失败"
        rm -f "$PID_FILE"
        exit 1
    fi
}

stop_service() {
    if ! check_status; then
        echo "⚠️  Topic Hub 没有在运行"
        rm -f "$PID_FILE"
        exit 0
    fi

    PID=$(get_pid)
    echo "正在停止 Topic Hub (PID: $PID)..."

    # Try graceful shutdown first
    kill $PID 2>/dev/null || true

    # Wait up to 5 seconds
    for i in 1 2 3 4 5; do
        if ! kill -0 $PID 2>/dev/null; then
            echo "✅ Topic Hub 已停止"
            rm -f "$PID_FILE"
            return 0
        fi
        sleep 1
    done

    # Force kill if still running
    echo "强制停止..."
    kill -9 $PID 2>/dev/null || true
    pkill -9 -f "uvicorn web.backend.app.main" 2>/dev/null || true
    rm -f "$PID_FILE"
    echo "✅ Topic Hub 已停止"
}

restart_service() {
    echo "重启 Topic Hub..."
    stop_service
    sleep 1
    start_service
}

show_status() {
    if check_status; then
        PID=$(get_pid)
        echo "✅ Topic Hub 正在运行"
        echo "   PID: $PID"
        echo "   端口: $PORT"
        echo "   访问: http://$HOST:$PORT"
    else
        echo "⚠️  Topic Hub 没有在运行"
    fi
}

show_help() {
    echo "Usage: ./start.sh [command]"
    echo ""
    echo "Commands:"
    echo "  start    启动服务 (默认)"
    echo "  stop     停止服务"
    echo "  restart  重启服务"
    echo "  status   查看服务状态"
    echo ""
    echo "Environment Variables:"
    echo "  MODE     运行模式: development (默认) 或 production"
    echo "  HOST     绑定地址 (默认: 0.0.0.0)"
    echo "  PORT     绑定端口 (默认: 8000)"
    echo ""
    echo "Examples:"
    echo "  ./start.sh                    # 启动开发模式"
    echo "  ./start.sh start              # 启动服务"
    echo "  ./start.sh stop               # 停止服务"
    echo "  ./start.sh restart            # 重启服务"
    echo "  MODE=production ./start.sh    # 启动生产模式"
    echo "  PORT=8080 ./start.sh          # 使用 8080 端口"
}

# Main command handler
case $CMD in
    start)
        start_service
        ;;
    stop)
        stop_service
        ;;
    restart)
        restart_service
        ;;
    status)
        show_status
        ;;
    help|-h|--help)
        show_help
        ;;
    *)
        echo "❌ 未知命令: $CMD"
        echo ""
        show_help
        exit 1
        ;;
esac
