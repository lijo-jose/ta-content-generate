#!/bin/bash

# Initialize both syllabus_db and content_db in shared PostgreSQL
# Run this after starting docker-compose for the first time

set -e

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo "🔧 Initializing databases..."
echo ""

# Check if postgres container is running
if ! docker ps | grep -q postgres; then
    echo -e "${RED}❌ PostgreSQL container not running${NC}"
    echo "Please start services first:"
    echo "  docker-compose up -d postgres"
    exit 1
fi

echo -e "${YELLOW}Waiting for PostgreSQL to be ready...${NC}"
sleep 5

# Create syllabus_db
echo -e "${YELLOW}Creating syllabus_db database...${NC}"
docker exec -i postgres psql -U postgres -c "CREATE DATABASE syllabus_db;" 2>/dev/null || {
    echo -e "${YELLOW}Database syllabus_db already exists${NC}"
}

# Create content_db
echo -e "${YELLOW}Creating content_db database...${NC}"
docker exec -i postgres psql -U postgres -c "CREATE DATABASE content_db;" 2>/dev/null || {
    echo -e "${YELLOW}Database content_db already exists${NC}"
}

echo ""
echo -e "${GREEN}✅ Databases initialized!${NC}"
echo ""

# Show databases
echo "Available databases:"
docker exec -i postgres psql -U postgres -c "\l" | grep -E "syllabus_db|content_db"

echo ""
echo -e "${GREEN}Next steps:${NC}"
echo "  1. Start all services: docker-compose up -d"
echo "  2. Run syllabus migrations (if needed)"
echo "  3. Run content migrations: docker exec -it content-api alembic upgrade head"
