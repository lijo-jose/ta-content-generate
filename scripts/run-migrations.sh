#!/bin/bash

# Run Alembic migrations for content backend
# This creates all tables in the content_db database

set -e

echo "🔧 Running content database migrations..."

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Check if content-backend container is running
if ! docker ps | grep -q "content_backend"; then
    echo -e "${RED}❌ Content backend container not running${NC}"
    echo "Please start the service first:"
    echo "  docker compose up -d content-backend"
    exit 1
fi

echo -e "${YELLOW}Checking database connection...${NC}"

# Wait for backend to be ready
sleep 2

echo -e "${YELLOW}Creating initial migration (if needed)...${NC}"

# Generate initial migration if versions folder is empty
if [ -z "$(ls -A backend/alembic/versions 2>/dev/null)" ]; then
    echo -e "${BLUE}No migrations found, creating initial migration...${NC}"
    docker exec content_backend alembic revision --autogenerate -m "Initial content schema"
    echo -e "${GREEN}✓ Initial migration created${NC}"
else
    echo -e "${GREEN}✓ Migrations already exist${NC}"
fi

echo ""
echo -e "${YELLOW}Running migrations...${NC}"

# Run migrations
docker exec content_backend alembic upgrade head

echo ""
echo -e "${GREEN}✅ Migrations completed successfully!${NC}"

echo ""
echo "Verifying tables..."

# Get postgres credentials from environment or use defaults
POSTGRES_USER=${POSTGRES_USER:-syllabus}

# Show tables in content_db
docker exec syllabus_postgres psql -U ${POSTGRES_USER} -d content_db -c "\dt"

echo ""
echo -e "${GREEN}✅ Content database is ready!${NC}"
echo ""
echo "Next steps:"
echo "  - Check API docs: http://localhost:8001/docs"
echo "  - Check health: curl http://localhost:8001/health"
echo "  - View logs: docker compose logs -f content-backend"
