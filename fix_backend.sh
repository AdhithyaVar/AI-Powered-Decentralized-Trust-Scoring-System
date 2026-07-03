#!/bin/bash

# Fix Backend Script - Clear Python cache and restart

echo "🔧 Fixing Backend Issues..."

# Navigate to project root
cd "$(dirname "$0")"

# Stop all containers
echo "📦 Stopping Docker containers..."
cd docker
docker-compose down

# Remove Python cache files
echo "🗑️  Clearing Python cache..."
find ../backend -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
find ../backend -type f -name "*.pyc" -delete 2>/dev/null || true
find ../backend -type f -name "*.pyo" -delete 2>/dev/null || true

# Rebuild backend image
echo "🔨 Rebuilding backend image..."
docker-compose build --no-cache backend

# Start containers
echo "🚀 Starting containers..."
docker-compose up -d

echo "✅ Backend fixed! Checking logs..."
sleep 5
docker-compose logs backend --tail=50

echo ""
echo "✨ Done! Backend should be running now."
echo "📊 Check status: docker-compose ps"
echo "📋 View logs: docker-compose logs backend -f"
