#!/bin/bash

# Content Generator - Setup Script (Shared Infrastructure)
# Uses PostgreSQL and Qdrant from syllabus microservice

set -e  # Exit on error

echo "========================================================"
echo "Content Generator - Setup (Shared Infrastructure)"
echo "========================================================"
echo ""

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

# Step 1: Check if syllabus services are running
echo -e "${YELLOW}[1/6] Checking shared infrastructure...${NC}"

if ! docker ps | grep -q postgres; then
    echo -e "${RED}✗ PostgreSQL container not running${NC}"
    echo ""
    echo "The content service needs PostgreSQL from syllabus."
    echo "Please start syllabus services first:"
    echo ""
    echo "  cd /Users/lijojose/work/tulio-academy/syllabus"
    echo "  docker-compose up -d"
    echo ""
    exit 1
fi
echo -e "${GREEN}✓ PostgreSQL is running${NC}"

if ! docker ps | grep -q qdrant; then
    echo -e "${YELLOW}⚠ Qdrant not running (optional for Phase 1)${NC}"
else
    echo -e "${GREEN}✓ Qdrant is running${NC}"
fi

# Step 2: Check if .env exists
echo ""
echo -e "${YELLOW}[2/6] Checking environment configuration...${NC}"

if [ ! -f .env ]; then
    echo -e "${YELLOW}Creating .env file from template...${NC}"
    cp .env.example .env
    echo -e "${GREEN}✓ Created .env file${NC}"
    echo ""
    echo -e "${YELLOW}⚠ IMPORTANT: Edit .env and add your OPENAI_API_KEY${NC}"
    echo "  Open .env and set: OPENAI_API_KEY=sk-your-actual-key"
    echo ""
    read -p "Press enter after you've added your API key..."
else
    echo -e "${GREEN}✓ .env file exists${NC}"
fi

# Check if OpenAI key is set
if grep -q "sk-your-api-key-here" .env 2>/dev/null || grep -q "OPENAI_API_KEY=$" .env 2>/dev/null; then
    echo -e "${RED}✗ OpenAI API key not configured in .env${NC}"
    echo "  Please edit .env and add your actual API key"
    exit 1
fi

echo -e "${GREEN}✓ OpenAI API key is configured${NC}"

# Step 3: Initialize content_db database
echo ""
echo -e "${YELLOW}[3/6] Initializing content_db database...${NC}"

./scripts/init-content-db.sh

# Step 4: Start content service
echo ""
echo -e "${YELLOW}[4/6] Starting content service...${NC}"
docker-compose up -d content-api

echo ""
echo "Waiting for content API to be ready..."
sleep 5

# Check if API is responding
for i in {1..30}; do
    if curl -s http://localhost:8001/health > /dev/null 2>&1; then
        echo -e "${GREEN}✓ Content API is ready${NC}"
        break
    fi
    if [ $i -eq 30 ]; then
        echo -e "${RED}✗ Content API failed to start${NC}"
        echo "Check logs: docker-compose logs content-api"
        exit 1
    fi
    sleep 1
done

# Step 5: Run migrations
echo ""
echo -e "${YELLOW}[5/6] Creating database tables...${NC}"
docker exec -it content-api alembic upgrade head

echo ""
echo -e "${GREEN}✓ Database tables created${NC}"

# Step 6: Verify installation
echo ""
echo -e "${YELLOW}[6/6] Verifying installation...${NC}"

if curl -s http://localhost:8001/health > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Content API is responding${NC}"
else
    echo -e "${RED}✗ Content API is not responding${NC}"
    exit 1
fi

# Check database tables
TABLE_COUNT=$(docker exec -i postgres psql -U postgres -d content_db -t -c "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='public';" 2>/dev/null | tr -d ' ')

if [ "$TABLE_COUNT" -gt 0 ]; then
    echo -e "${GREEN}✓ Database tables created ($TABLE_COUNT tables)${NC}"
else
    echo -e "${RED}✗ No tables found in database${NC}"
fi

echo ""
echo "========================================================"
echo -e "${GREEN}✅ Setup Complete!${NC}"
echo "========================================================"
echo ""
echo "Services running:"
echo "  • Content API:    http://localhost:8001"
echo "  • API Docs:       http://localhost:8001/docs"
echo "  • Health Check:   http://localhost:8001/health"
echo ""
echo "Shared services (from syllabus):"
echo "  • PostgreSQL:     localhost:5432 (content_db)"
echo "  • Qdrant:         http://localhost:6333"
echo ""
echo "Useful commands:"
echo "  Check status:     ./scripts/check-status.sh"
echo "  View logs:        docker-compose logs -f content-api"
echo "  Stop service:     docker-compose down"
echo "  Restart:          docker-compose restart content-api"
echo ""
echo -e "${GREEN}Ready for Phase 2 development!${NC}"
echo "========================================================"
