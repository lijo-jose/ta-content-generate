#!/bin/bash

# Initialize content_db database in shared PostgreSQL instance
# Run this after starting syllabus docker-compose

set -e

echo "🔧 Initializing content_db database..."

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check if postgres container is running
if ! docker ps | grep -q postgres; then
    echo -e "${RED}❌ PostgreSQL container not running${NC}"
    echo "Please start syllabus services first:"
    echo "  cd ../syllabus && docker-compose up -d"
    exit 1
fi

echo -e "${YELLOW}Creating content_db database if it doesn't exist...${NC}"

# Create the database (will fail silently if exists)
docker exec -i postgres psql -U postgres -c "CREATE DATABASE content_db;" 2>/dev/null || {
    echo -e "${YELLOW}Database content_db already exists${NC}"
}

# Verify database exists
DB_EXISTS=$(docker exec -i postgres psql -U postgres -tAc "SELECT 1 FROM pg_database WHERE datname='content_db'")

if [ "$DB_EXISTS" = "1" ]; then
    echo -e "${GREEN}✅ Database content_db is ready${NC}"
    
    # Show database info
    echo ""
    echo "Database Information:"
    docker exec -i postgres psql -U postgres -c "\l content_db"
    
    echo ""
    echo -e "${GREEN}✅ You can now run migrations:${NC}"
    echo "  cd /Users/lijojose/work/tulio-academy/content"
    echo "  docker-compose up -d"
    echo "  docker exec -it content-api alembic upgrade head"
else
    echo -e "${RED}❌ Failed to create database${NC}"
    exit 1
fi
