#!/bin/bash

# Content Generator - Status Check Script
# Checks the health of all services

echo "================================================"
echo "Content Generator - System Status Check"
echo "================================================"
echo ""

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo -e "${RED}✗ Docker is not running${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Docker is running${NC}"
echo ""

# Check Docker Compose services
echo "Docker Compose Services:"
echo "------------------------"
docker-compose ps

echo ""
echo "Service Health Checks:"
echo "----------------------"

# Check content-api
if curl -s http://localhost:8001/health > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Content API (port 8001)${NC}"
    # Get detailed health info
    curl -s http://localhost:8001/health | python3 -m json.tool 2>/dev/null || echo "  (running, but response not JSON)"
else
    echo -e "${RED}✗ Content API (port 8001) - Not responding${NC}"
fi

echo ""

# Check content-postgres
if docker-compose exec -T content-postgres pg_isready -U content_user > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Content PostgreSQL (port 5433)${NC}"
else
    echo -e "${RED}✗ Content PostgreSQL (port 5433) - Not ready${NC}"
fi

echo ""

# Check Qdrant (if running)
if curl -s http://localhost:6333/healthz > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Qdrant (port 6333)${NC}"
else
    echo -e "${YELLOW}○ Qdrant (port 6333) - Not running (optional)${NC}"
fi

echo ""

# Check recent logs for errors
echo "Recent Errors in Logs:"
echo "----------------------"
ERROR_COUNT=$(docker-compose logs --tail=100 2>/dev/null | grep -i error | wc -l)
if [ "$ERROR_COUNT" -eq 0 ]; then
    echo -e "${GREEN}✓ No errors in recent logs${NC}"
else
    echo -e "${YELLOW}⚠ Found $ERROR_COUNT error(s) in recent logs${NC}"
    echo "  Run 'docker-compose logs' to see details"
fi

echo ""
echo "================================================"
echo "Quick Commands:"
echo "  View logs:      docker-compose logs -f"
echo "  Restart API:    docker-compose restart content-api"
echo "  Stop all:       docker-compose down"
echo "  API docs:       http://localhost:8001/docs"
echo "================================================"
