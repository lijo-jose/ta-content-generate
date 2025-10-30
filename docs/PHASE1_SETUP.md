# Phase 1 Implementation - Getting Started

**Status:** ✅ Foundation Setup Complete  
**Date:** October 30, 2025

---

## 🎉 What's Been Set Up

### Backend Structure
```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py                    # FastAPI application
│   ├── api/
│   │   └── v1/
│   │       ├── __init__.py
│   │       └── endpoints/
│   │           ├── health.py      # Health check endpoints
│   │           └── content.py     # Content management (stub)
│   ├── core/
│   │   ├── config.py              # Configuration settings
│   │   └── database.py            # Database connection
│   ├── models/
│   │   ├── __init__.py
│   │   └── content.py             # SQLAlchemy models
│   └── schemas/
│       ├── __init__.py
│       └── content.py             # Pydantic schemas
├── alembic/                       # Database migrations
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
├── requirements.txt
├── Dockerfile
└── alembic.ini

frontend/                          # To be created in next step
```

### Database Models Created
- ✅ `content_items` - Main content storage
- ✅ `content_versions` - Version history
- ✅ `generation_requests` - LLM request tracking
- ✅ `generation_metrics` - Aggregate metrics

### API Endpoints (Stubs)
- ✅ `GET /health` - Health check with dependency status
- ✅ `GET /health/ready` - Readiness probe
- ✅ `GET /health/live` - Liveness probe
- ✅ `GET /api/v1/content` - List content (stub)
- ✅ `GET /api/v1/content/{id}` - Get content (stub)

---

## 🚀 Quick Start

### Step 1: Set Up Environment

```bash
cd /Users/lijojose/work/tulio-academy/content

# Copy environment template
cp .env.example .env

# Edit .env and add your OpenAI API key
# OPENAI_API_KEY=sk-your-actual-key-here
```

### Step 2: Start the Services

**Option A: Content service only (assumes syllabus running separately)**
```bash
# Start just content generator
docker-compose up -d content-postgres content-api
```

**Option B: With Qdrant (if not already running)**
```bash
# Start content + qdrant
docker-compose --profile with-qdrant up -d
```

**Option C: With admin tools**
```bash
# Start content + pgadmin
docker-compose --profile with-admin up -d
```

### Step 3: Create Database Tables

```bash
# Run migrations to create tables
docker-compose exec content-api alembic upgrade head
```

### Step 4: Verify Installation

```bash
# Check health
curl http://localhost:8001/health

# View API documentation
open http://localhost:8001/docs

# Check PgAdmin (if running)
open http://localhost:5050
```

---

## 🧪 Testing the Setup

### Test Health Endpoint

```bash
# Full health check
curl http://localhost:8001/health

# Expected response:
{
  "service": "content-generator",
  "status": "healthy",
  "version": "1.0.0",
  "environment": "development",
  "dependencies": {
    "database": "healthy",
    "syllabus_api": "unreachable: ..."  # Expected if syllabus not running
  }
}
```

### Test API Documentation

Visit: http://localhost:8001/docs

You should see the Swagger UI with:
- Health endpoints
- Content endpoints (stubs)

---

## 📝 Environment Variables

Required variables in `.env`:

```bash
# Database
DATABASE_URL=postgresql://content_user:content_pass@content-postgres:5432/content_db
CONTENT_DB_PASSWORD=content_pass

# OpenAI (REQUIRED)
OPENAI_API_KEY=sk-your-actual-api-key-here

# Optional: Syllabus integration (can add later)
SYLLABUS_API_URL=http://syllabus-api:8000

# Optional: Qdrant (can add later)
QDRANT_URL=http://qdrant:6333
```

---

## 🔧 Development Commands

### Backend Commands

```bash
# View logs
docker-compose logs -f content-api

# Access container shell
docker-compose exec content-api bash

# Run Python shell with app context
docker-compose exec content-api python

# Create a new migration
docker-compose exec content-api alembic revision --autogenerate -m "description"

# Apply migrations
docker-compose exec content-api alembic upgrade head

# Rollback migration
docker-compose exec content-api alembic downgrade -1

# Check current migration
docker-compose exec content-api alembic current
```

### Database Commands

```bash
# Access PostgreSQL
docker-compose exec content-postgres psql -U content_user -d content_db

# List tables
docker-compose exec content-postgres psql -U content_user -d content_db -c "\dt"

# Check table structure
docker-compose exec content-postgres psql -U content_user -d content_db -c "\d content_items"

# Query content
docker-compose exec content-postgres psql -U content_user -d content_db -c "SELECT * FROM content_items LIMIT 5;"
```

### Docker Commands

```bash
# Start services
docker-compose up -d

# Stop services
docker-compose down

# Restart a service
docker-compose restart content-api

# View all logs
docker-compose logs -f

# Rebuild after code changes
docker-compose up -d --build

# Reset everything (including data)
docker-compose down -v
docker-compose up -d
docker-compose exec content-api alembic upgrade head
```

---

## 🐛 Troubleshooting

### Port Already in Use

```bash
# If port 8001 is taken
docker ps
docker stop <container-name>

# Or change port in docker-compose.yml
ports:
  - "8002:8001"  # Use 8002 instead
```

### Database Connection Error

```bash
# Check if PostgreSQL is running
docker-compose ps content-postgres

# Check logs
docker-compose logs content-postgres

# Restart database
docker-compose restart content-postgres
```

### Migration Errors

```bash
# If migration fails, check current state
docker-compose exec content-api alembic current

# Stamp database to specific version
docker-compose exec content-api alembic stamp head

# Recreate database (WARNING: loses data)
docker-compose down -v
docker-compose up -d content-postgres
# Wait for DB to be ready
docker-compose exec content-api alembic upgrade head
```

### Can't Connect to Syllabus API

This is expected if syllabus service isn't running. The content service can still operate independently.

To connect to syllabus:
1. Make sure syllabus service is running on port 8000
2. Update SYLLABUS_API_URL in .env
3. Restart content-api: `docker-compose restart content-api`

---

## ✅ Verification Checklist

- [ ] .env file created with OPENAI_API_KEY
- [ ] Docker containers running (`docker-compose ps`)
- [ ] Database tables created (check with `\dt` in psql)
- [ ] Health endpoint returns "healthy" status
- [ ] API docs accessible at http://localhost:8001/docs
- [ ] Logs show no errors (`docker-compose logs`)

---

## 📋 Next Steps (Phase 2)

Now that the foundation is set up, we'll implement:

1. **Syllabus Client** - Integration with syllabus microservice
2. **LLM Service** - OpenAI integration for content generation
3. **Content Generation** - First working content generation endpoint
4. **Validation Service** - Content format validation
5. **Quality Scoring** - Basic quality metrics

See [IMPLEMENTATION_PLAN.md](./IMPLEMENTATION_PLAN.md) for full roadmap.

---

## 🆘 Need Help?

### Check Status
```bash
# Full system check
./scripts/check-status.sh  # We'll create this

# Or manually:
docker-compose ps
curl http://localhost:8001/health
docker-compose logs --tail=50
```

### Common Issues

**Issue**: Module import errors  
**Solution**: Restart the API container
```bash
docker-compose restart content-api
```

**Issue**: Database not initialized  
**Solution**: Run migrations
```bash
docker-compose exec content-api alembic upgrade head
```

**Issue**: Changes not reflected  
**Solution**: Rebuild container
```bash
docker-compose up -d --build content-api
```

---

**Phase 1 Complete! Ready for Phase 2? 🚀**
