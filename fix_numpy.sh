#!/bin/bash

echo "🔧 Fixing NumPy Compatibility Issue..."
echo ""

cd "$(dirname "$0")"

echo "📦 Stopping backend container..."
cd docker
docker-compose stop backend

echo "🗑️  Removing old Python packages cache..."
docker-compose exec backend pip cache purge 2>/dev/null || true

echo "🔨 Rebuilding backend with fixed dependencies..."
docker-compose build --no-cache backend

echo "🚀 Starting backend..."
docker-compose up -d backend

echo ""
echo "⏳ Waiting for backend to start (10 seconds)..."
sleep 10

echo ""
echo "📋 Checking backend logs..."
docker-compose logs backend --tail=30

echo ""
echo "✅ Fix applied!"
echo ""
echo "🧪 Test the ML models:"
echo "   curl http://localhost:8000/api/ml/models/test"
echo ""
echo "📊 Check status:"
echo "   docker-compose ps"
echo ""
