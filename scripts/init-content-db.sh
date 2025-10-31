#!/bin/bash

# Initialize content_db database in shared PostgreSQL instance
# Run this after starting docker compose

set -e

echo "🔧 Initializing content_db database..."

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check if postgres container is running
if ! docker ps | grep -q "syllabus_postgres"; then
    echo -e "${RED}❌ PostgreSQL container not running${NC}"
    echo "Please start services first:"
    echo "  docker compose up -d postgres"
    exit 1
fi

echo -e "${YELLOW}Creating content_db database if it doesn't exist...${NC}"

# Get postgres credentials from environment or use defaults
POSTGRES_USER=${POSTGRES_USER:-syllabus}
POSTGRES_PASSWORD=${POSTGRES_PASSWORD:-syllabus_dev_password}

# Create the database (will show error if exists, which is fine)
docker exec syllabus_postgres psql -U ${POSTGRES_USER} -c "CREATE DATABASE content_db;" 2>/dev/null || {
    echo -e "${YELLOW}Database content_db already exists${NC}"
}

# Verify database exists
DB_EXISTS=$(docker exec syllabus_postgres psql -U ${POSTGRES_USER} -tAc "SELECT 1 FROM pg_database WHERE datname='content_db'")

if [ "$DB_EXISTS" = "1" ]; then
    echo -e "${GREEN}✅ Database content_db is ready${NC}"
    
    # Show database info
    echo ""
    echo "Database Information:"
    docker exec syllabus_postgres psql -U ${POSTGRES_USER} -c "\l content_db"
    
    echo ""
    echo -e "${GREEN}✅ Database initialized successfully${NC}"
    echo ""
    echo "Next steps:"
    echo "  1. Start content backend: docker compose up -d content-backend"
    echo "  2. Run migrations: ./scripts/run-migrations.sh"
else
    echo -e "${RED}❌ Failed to create database${NC}"
    exit 1
fi
