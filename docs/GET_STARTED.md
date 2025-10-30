# Get Started - Content Generator

**Quick Start Guide** - Get the content generator running in 3 steps!

**Prerequisites:**
- Docker and Docker Compose installed
- **Syllabus microservice running** (provides PostgreSQL and Qdrant)
- OpenAI API key

> 📘 **Note:** This service shares PostgreSQL and Qdrant with the syllabus service.  
> See [SHARED_INFRASTRUCTURE.md](./SHARED_INFRASTRUCTURE.md) for details.

---

## 🚀 Quick Start (3 Steps)

### Step 0: Start Syllabus Services (if not running)

```bash
cd /Users/lijojose/work/tulio-academy/syllabus
docker-compose up -d
```

This starts the shared infrastructure:
- ✅ PostgreSQL (both syllabus_db and content_db)
- ✅ Qdrant vector database
- ✅ Syllabus API

### Step 1: Initialize Content Database

```bash
cd /Users/lijojose/work/tulio-academy/content
./scripts/init-content-db.sh
```

```bash
cd /Users/lijojose/work/tulio-academy/content

# Copy environment template
cp .env.example .env

# Edit .env and add your OpenAI API key
nano .env
# or
code .env

# Find this line and replace with your actual key:
# OPENAI_API_KEY=sk-your-api-key-here
```

### Step 2: Run Setup Script (3 minutes)

```bash
# Automated setup - does everything!
./scripts/setup.sh
```

This will:
- ✅ Create .env if missing
- ✅ Start Docker containers
- ✅ Create database tables
- ✅ Verify installation

### Step 3: Verify It's Working

```bash
# Check health
curl http://localhost:8001/health

# View API docs
open http://localhost:8001/docs

# Check status
./scripts/check-status.sh
```

---

## 🎯 What You Can Do Now

### Explore the API
Visit http://localhost:8001/docs to see:
- Health check endpoints ✅
- Content management endpoints (stubs)
- Interactive API testing

### Check the Database
```bash
# View tables
docker-compose exec content-postgres psql -U content_user -d content_db -c "\dt"

# See table structure
docker-compose exec content-postgres psql -U content_user -d content_db -c "\d content_items"
```

### View Logs
```bash
# All logs
docker-compose logs -f

# Just API
docker-compose logs -f content-api

# Just database
docker-compose logs -f content-postgres
```

---

## 📁 Project Structure

```
content/
├── backend/              # FastAPI backend ✅
│   ├── app/
│   │   ├── api/         # API endpoints
│   │   ├── core/        # Configuration & database
│   │   ├── models/      # SQLAlchemy models
│   │   ├── schemas/     # Pydantic schemas
│   │   └── main.py      # FastAPI app
│   ├── alembic/         # Database migrations
│   ├── Dockerfile       # Container image
│   └── requirements.txt # Python dependencies
│
├── scripts/
│   ├── setup.sh         # ⭐ Auto setup script
│   └── check-status.sh  # Status checker
│
├── docker-compose.yml   # Services configuration
├── .env                 # Your configuration (add API key!)
└── PHASE1_SETUP.md      # Detailed setup guide
```

---

## 🛠️ Common Commands

```bash
# Start services
docker-compose up -d

# Stop services
docker-compose down

# Restart API (after code changes)
docker-compose restart content-api

# View logs
docker-compose logs -f

# Check status
./scripts/check-status.sh

# Access database
docker-compose exec content-postgres psql -U content_user -d content_db

# Run migrations
docker-compose exec content-api alembic upgrade head

# Create new migration
docker-compose exec content-api alembic revision --autogenerate -m "description"
```

---

## 📚 Documentation

- **[PHASE1_SETUP.md](./PHASE1_SETUP.md)** - Detailed setup guide
- **[IMPLEMENTATION_PLAN.md](./IMPLEMENTATION_PLAN.md)** - Full roadmap
- **[MODULAR_ARCHITECTURE.md](./MODULAR_ARCHITECTURE.md)** - Architecture
- **[EXTENSIBLE_CONTENT_DESIGN.md](./EXTENSIBLE_CONTENT_DESIGN.md)** - Data design

---

## ✅ Verification Checklist

After running setup, verify:

- [ ] `.env` file exists with your OpenAI API key
- [ ] Docker containers are running: `docker-compose ps`
- [ ] Database is accessible: `docker-compose exec content-postgres pg_isready`
- [ ] API responds: `curl http://localhost:8001/health`
- [ ] API docs load: http://localhost:8001/docs
- [ ] No errors in logs: `docker-compose logs --tail=50`

---

## 🐛 Troubleshooting

### Port Already in Use?
```bash
# Check what's using port 8001
lsof -i :8001

# Or change port in docker-compose.yml
```

### Database Connection Error?
```bash
# Check database logs
docker-compose logs content-postgres

# Restart database
docker-compose restart content-postgres
```

### API Not Starting?
```bash
# Check logs for errors
docker-compose logs content-api

# Rebuild container
docker-compose up -d --build content-api
```

### Need to Reset Everything?
```bash
# WARNING: This deletes all data!
docker-compose down -v
./scripts/setup.sh
```

---

## 🎯 Next Steps: Phase 2

Now that the foundation is ready, we'll implement:

1. **Syllabus Integration** - Connect to syllabus microservice
2. **LLM Service** - OpenAI integration for generation
3. **Content Generation** - First working generation endpoint
4. **Validation** - Content format validation
5. **Quality Scoring** - Basic quality metrics

Expected timeline: 1-2 weeks

---

## 🆘 Need Help?

### Quick Diagnostics
```bash
# Run status check
./scripts/check-status.sh

# View recent logs
docker-compose logs --tail=100

# Check service health
curl http://localhost:8001/health | python3 -m json.tool
```

### Common Issues Reference

**Issue**: "Module not found" errors  
**Fix**: `docker-compose restart content-api`

**Issue**: Migration errors  
**Fix**: `docker-compose exec content-api alembic upgrade head`

**Issue**: Permission errors  
**Fix**: `chmod +x scripts/*.sh`

---

## 📊 What's Built

### Backend APIs ✅
- Health check endpoint with dependency status
- Content CRUD endpoints (stubs ready for implementation)
- Automatic API documentation
- CORS configured for frontend

### Database ✅
- 4 tables created (content_items, content_versions, generation_requests, generation_metrics)
- Indexes for performance
- JSONB for flexible content
- Audit trails and soft deletes

### Infrastructure ✅
- Docker Compose setup
- PostgreSQL with health checks
- Hot-reload for development
- Volume persistence
- Network isolation

---

## ✨ Success!

**You now have a working Content Generator backend!**

Next up:
1. Integrate with syllabus service (Phase 2)
2. Add LLM generation (Phase 2)
3. Build frontend (Phase 2-3)

**Time to generate some content! 🚀**

---

**Questions? Check [PHASE1_SETUP.md](./PHASE1_SETUP.md) for detailed information.**
