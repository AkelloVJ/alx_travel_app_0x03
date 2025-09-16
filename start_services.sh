#!/bin/bash

# ALX Travel App - Service Startup Script
# This script helps start all required services for the travel app

echo "🚀 Starting ALX Travel App Services"
echo "=================================="

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "❌ Virtual environment not found. Please run setup first."
    exit 1
fi

# Activate virtual environment
echo "📦 Activating virtual environment..."
source venv/bin/activate

# Check if RabbitMQ is running
echo "🐰 Checking RabbitMQ status..."
if ! systemctl is-active --quiet rabbitmq-server; then
    echo "⚠️  RabbitMQ is not running. Starting RabbitMQ..."
    sudo systemctl start rabbitmq-server
    if [ $? -eq 0 ]; then
        echo "✅ RabbitMQ started successfully"
    else
        echo "❌ Failed to start RabbitMQ. Please install and start it manually."
        echo "   Ubuntu/Debian: sudo apt install rabbitmq-server && sudo systemctl start rabbitmq-server"
        echo "   macOS: brew install rabbitmq && brew services start rabbitmq"
        exit 1
    fi
else
    echo "✅ RabbitMQ is already running"
fi

# Run database migrations
echo "🗄️  Running database migrations..."
python manage.py migrate

# Start Celery worker in background
echo "⚙️  Starting Celery worker..."
celery -A alx_travel_app worker -l info &
CELERY_PID=$!

# Wait a moment for Celery to start
sleep 3

# Check if Celery worker is running
if ps -p $CELERY_PID > /dev/null; then
    echo "✅ Celery worker started successfully (PID: $CELERY_PID)"
else
    echo "❌ Failed to start Celery worker"
    exit 1
fi

# Start Django development server
echo "🌐 Starting Django development server..."
echo ""
echo "🎉 All services are now running!"
echo "=================================="
echo "📊 Services Status:"
echo "   - RabbitMQ: ✅ Running"
echo "   - Celery Worker: ✅ Running (PID: $CELERY_PID)"
echo "   - Django Server: 🚀 Starting..."
echo ""
echo "🌍 Access the application at: http://localhost:8000"
echo "📚 API Documentation: http://localhost:8000/swagger/"
echo "📧 Email tasks will be processed in the background"
echo ""
echo "Press Ctrl+C to stop all services"

# Start Django server (this will block)
python manage.py runserver

# Cleanup function
cleanup() {
    echo ""
    echo "🛑 Stopping services..."
    kill $CELERY_PID 2>/dev/null
    echo "✅ Services stopped"
    exit 0
}

# Set up signal handlers
trap cleanup SIGINT SIGTERM

# Wait for Django server to finish
wait
