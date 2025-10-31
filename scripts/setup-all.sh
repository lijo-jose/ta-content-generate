#!/bin/bash

# Complete setup script for Content Generator
# This script:
# 1. Starts all services (syllabus + content)
# 2. Initializes content_db database
# 3. Runs migrations
# 4. Verifies everything is working

set -e

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}"
echo "╔════════════════════════════════════════════════════════════════╗"
echo "║     Content Generator - Complete Setup                        ║"
echo "║     (Syllabus + Content Backend + Shared Infrastructure)      ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo -e "${NC}"
echo ""

# Step 1: Check prerequisites
echo -e "${YELLOW}[1/6] Checking prerequisites...${NC}"

if ! command -v docker &> /dev/null; then
    echo -e "${RED}❌ Docker not found${NC}"
    exit 1
fi
echo -e "${GREEN}✓ Docker found${NC}"

if ! docker compose version &> /dev/null; then
    echo -e "${RED}❌ Docker Compose not found${NC}"
    exit 1
fi
echo -e "${GREEN}✓ Docker Compose found${NC}"

# Step 2: Check .env file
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
if grep -q "sk-your-api-key-here" .env 2>/dev/null || grep -q "OPENAI_API_KEY=$" .env 2>/dev/null || ! grep -q "OPENAI_API_KEY=sk-" .env 2>/dev/null; then
    echo -e "${RED}✗ OpenAI API key not configured in .env${NC}"
    echo "  Please edit .env and add your actual API key (starts with sk-)"
    exit 1
fi

echo -e "${GREEN}✓ OpenAI API key is configured${NC}"

# Step 3: Start services
echo ""
echo -e "${YELLOW}[3/6] Starting all services...${NC}"
echo "This will start:"
echo "  - PostgreSQL (shared)"
echo "  - Qdrant (shared)"
echo "  - Syllabus Backend"
echo "  - Content Backend"
echo "  - Syllabus Frontend"
echo ""

docker compose up -d

echo ""
echo -e "${YELLOW}Waiting for services to be healthy...${NC}"
sleep 10

# Check PostgreSQL
for i in {1..30}; do
    if docker exec syllabus_postgres pg_isready -U syllabus > /dev/null 2>&1; then
        echo -e "${GREEN}✓ PostgreSQL is ready${NC}"
        break
    fi
    if [ $i -eq 30 ]; then
        echo -e "${RED}✗ PostgreSQL failed to start${NC}"
        exit 1
    fi
    sleep 1
done

# Check Qdrant
if curl -s http://localhost:6333/healthz > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Qdrant is ready${NC}"
else
    echo -e "${YELLOW}⚠ Qdrant not responding (may still be starting)${NC}"
fi

# Step 4: Initialize content_db
echo ""
echo -e "${YELLOW}[4/6] Initializing content_db database...${NC}"

./scripts/init-content-db.sh

# Step 5: Run migrations
echo ""
echo -e "${YELLOW}[5/6] Running database migrations...${NC}"

# Wait a bit for content-backend to be fully ready
sleep 5

./scripts/run-migrations.sh

# Step 6: Verify everything
echo ""
echo -e "${YELLOW}[6/6] Verifying installation...${NC}"

# Check syllabus backend
if curl -s http://localhost:8000/health > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Syllabus API is responding${NC}"
else
    echo -e "${YELLOW}⚠ Syllabus API not responding yet${NC}"
fi

# Check content backend
if curl -s http://localhost:8001/health > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Content API is responding${NC}"
else
    echo -e "${YELLOW}⚠ Content API not responding yet${NC}"
fi

# Check frontend
if curl -s http://localhost:3000 > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Frontend is responding${NC}"
else
    echo -e "${YELLOW}⚠ Frontend not responding yet (may still be building)${NC}"
fi

echo ""
echo -e "${BLUE}"
echo "╔════════════════════════════════════════════════════════════════╗"
echo "║                     🎉 Setup Complete!                        ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo -e "${NC}"
echo ""
echo "Services are running:"
echo ""
echo "  📚 Syllabus System:"
echo "     - API:       http://localhost:8000"
echo "     - Docs:      http://localhost:8000/docs"
echo "     - Frontend:  http://localhost:3000"
echo ""
echo "  ✍️  Content Generator:"
echo "     - API:       http://localhost:8001"
echo "     - Docs:      http://localhost:8001/docs"
echo ""
echo "  🗄️  Shared Infrastructure:"
echo "     - PostgreSQL: localhost:5432"
echo "       • syllabus (main DB)"
echo "       • content_db (content DB)"
echo "     - Qdrant:    http://localhost:6333"
echo "       • Dashboard: http://localhost:6333/dashboard"
echo ""
echo "Useful commands:"
echo "  View logs:           docker compose logs -f"
echo "  View content logs:   docker compose logs -f content-backend"
echo "  Stop all:            docker compose down"
echo "  Restart content:     docker compose restart content-backend"
echo ""
echo "Database access:"
echo "  Syllabus DB:  docker exec -it syllabus_postgres psql -U syllabus -d syllabus"
echo "  Content DB:   docker exec -it syllabus_postgres psql -U syllabus -d content_db"
echo ""
echo -e "${GREEN}Ready to start developing! 🚀${NC}"
echo ""
