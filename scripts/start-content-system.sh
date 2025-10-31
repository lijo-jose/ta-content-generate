#!/bin/bash
# Start Content Generation System with Docker Compose
#
# This script starts only the content generation services:
# - PostgreSQL (shared)
# - Qdrant (shared)
# - Content Backend API
# - Content Frontend UI

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_ROOT"

echo "🚀 Starting Content Generation System..."
echo ""

# Check if .env file exists
if [ ! -f .env ]; then
    echo "⚠️  Warning: .env file not found"
    echo "   Creating from .env.example..."
    cp .env.example .env
    echo "   Please edit .env and add your OPENAI_API_KEY"
    echo ""
fi

# Start the services
echo "📦 Starting services..."
docker compose up -d postgres qdrant content-backend content-frontend

echo ""
echo "⏳ Waiting for services to be healthy..."
sleep 5

# Check service status
echo ""
echo "📊 Service Status:"
docker compose ps postgres qdrant content-backend content-frontend

echo ""
echo "✅ Content Generation System is running!"
echo ""
echo "🌐 Access Points:"
echo "   • Content UI:      http://localhost:3001"
echo "   • Content API:     http://localhost:8001/docs"
echo "   • Qdrant:          http://localhost:6333/dashboard"
echo ""
echo "📝 Next Steps:"
echo "   1. Initialize database:  ./scripts/init-content-db.sh"
echo "   2. Run migrations:       ./scripts/run-migrations.sh"
echo "   3. Open Content UI:      http://localhost:3001"
echo ""
echo "💡 Tips:"
echo "   • View logs:    docker compose logs -f content-backend content-frontend"
echo "   • Stop all:     docker compose down"
echo "   • Restart:      docker compose restart content-backend"
echo ""
