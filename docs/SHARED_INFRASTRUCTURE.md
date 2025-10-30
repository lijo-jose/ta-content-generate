# Shared Infrastructure Setup

This document explains how the content generator reuses infrastructure from the syllabus microservice.

**Last Updated:** October 30, 2025

---

## Architecture Overview

The content generator and syllabus services share infrastructure to:
- ✅ **Reduce resource usage** - Single PostgreSQL and Qdrant instances
- ✅ **Simplify deployment** - Fewer containers to manage
- ✅ **Enable communication** - Services on same Docker network
- ✅ **Lower costs** - Shared database and vector storage

```
┌─────────────────────────────────────────────────────────┐
│                  tulio-academy Network                   │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  ┌──────────────┐         ┌──────────────┐             │
│  │  Syllabus    │         │   Content    │             │
│  │  API :8000   │◄───────►│  API :8001   │             │
│  └──────┬───────┘         └──────┬───────┘             │
│         │                        │                      │
│         │  ┌─────────────────────┘                      │
│         │  │                                            │
│         ▼  ▼                                            │
│  ┌─────────────────┐      ┌──────────────┐            │
│  │   PostgreSQL    │      │   Qdrant     │            │
│  │   :5432         │      │   :6333      │            │
│  │                 │      │              │            │
│  │ ├─syllabus_db   │      │ ├─syllabus  │            │
│  │ └─content_db    │      │ └─content   │            │
│  └─────────────────┘      └──────────────┘            │
│                                                          │
└─────────────────────────────────────────────────────────┘
```

---

## Shared Services

### 1. PostgreSQL (Latest)
- **Container:** `postgres` (started by syllabus)
- **Image:** `postgres:latest`
- **Port:** `5432`
- **Databases:**
  - `syllabus_db` - Syllabus data
  - `content_db` - Content generator data (separate schema)
- **User:** `postgres` / `postgres`

**Why same instance?**
- Single PostgreSQL can handle multiple databases efficiently
- Reduces memory footprint (~200MB saved)
- Easier backup and maintenance
- Still fully isolated data between services

### 2. Qdrant Vector Database
- **Container:** `qdrant` (started by syllabus)
- **Image:** `qdrant/qdrant:latest`
- **Port:** `6333` (HTTP), `6334` (gRPC)
- **Collections:**
  - `syllabus` - Syllabus embeddings
  - `content_items` - Generated content embeddings

**Why shared?**
- Qdrant designed for multiple collections
- Saves ~100MB RAM
- Single endpoint for vector operations

### 3. Docker Network
- **Name:** `tulio-academy`
- **Type:** Bridge
- **Created by:** Syllabus docker-compose
- **Purpose:** Enable inter-service communication

---

## Setup Instructions

### Prerequisites
1. Syllabus microservice set up and running
2. Docker and Docker Compose installed
3. Shared network `tulio-academy` exists

### Step 1: Start Syllabus Services (if not running)

```bash
cd /Users/lijojose/work/tulio-academy/syllabus
docker-compose up -d
```

This starts:
- ✅ PostgreSQL (postgres container)
- ✅ Qdrant (qdrant container)
- ✅ Syllabus API (syllabus-api container)

Verify:
```bash
docker ps
# Should see: postgres, qdrant, syllabus-api
```

### Step 2: Initialize Content Database

The content service needs its own database in the shared PostgreSQL:

```bash
cd /Users/lijojose/work/tulio-academy/content
./scripts/init-content-db.sh
```

This script:
- Checks if postgres container is running
- Creates `content_db` database
- Verifies creation was successful

### Step 3: Configure Environment

```bash
# Copy example env file
cp .env.example .env

# Edit .env and add your OpenAI API key
nano .env
# Set: OPENAI_API_KEY=sk-your-actual-key
```

### Step 4: Start Content Service

```bash
docker-compose up -d
```

This starts only:
- ✅ Content API (content-api container)

**Note:** PostgreSQL and Qdrant are already running from syllabus!

### Step 5: Run Database Migrations

```bash
docker exec -it content-api alembic upgrade head
```

### Step 6: Verify

```bash
# Check all services
docker ps

# Test content API health
curl http://localhost:8001/health

# Check database
docker exec -it postgres psql -U postgres -c "\l"
# Should see both syllabus_db and content_db

# Check content tables
docker exec -it postgres psql -U postgres -d content_db -c "\dt"
```

---

## Starting and Stopping Services

### Start Everything

```bash
# Terminal 1 - Start syllabus (starts postgres, qdrant, syllabus-api)
cd /Users/lijojose/work/tulio-academy/syllabus
docker-compose up -d

# Terminal 2 - Start content (starts only content-api)
cd /Users/lijojose/work/tulio-academy/content
docker-compose up -d
```

### View Logs

```bash
# Content API logs
docker-compose logs -f content-api

# All services
docker-compose logs -f

# PostgreSQL logs
docker logs -f postgres

# Qdrant logs
docker logs -f qdrant
```

### Stop Services

```bash
# Stop content service (keeps postgres, qdrant running for syllabus)
cd /Users/lijojose/work/tulio-academy/content
docker-compose down

# Stop all services (stops everything including shared infrastructure)
cd /Users/lijojose/work/tulio-academy/syllabus
docker-compose down
```

---

## Database Access

### Access PostgreSQL

```bash
# Via docker exec
docker exec -it postgres psql -U postgres

# Connect to content_db
\c content_db

# List tables
\dt

# Query data
SELECT * FROM content_items LIMIT 5;
```

### Access Qdrant

```bash
# Qdrant Web UI
open http://localhost:6333/dashboard

# Check collections
curl http://localhost:6333/collections

# Check content collection
curl http://localhost:6333/collections/content_items
```

---

## Development Workflow

### Typical Development Session

```bash
# 1. Ensure syllabus services are running
cd /Users/lijojose/work/tulio-academy/syllabus
docker-compose ps

# 2. Start content service
cd /Users/lijojose/work/tulio-academy/content
docker-compose up -d

# 3. Watch logs
docker-compose logs -f content-api

# 4. Make code changes (hot reload enabled)
# Edit files in backend/app/

# 5. Run migrations if needed
docker exec -it content-api alembic revision --autogenerate -m "description"
docker exec -it content-api alembic upgrade head

# 6. Test API
curl http://localhost:8001/api/v1/content
```

### Database Migrations

```bash
# Create new migration
docker exec -it content-api alembic revision --autogenerate -m "add new field"

# Apply migrations
docker exec -it content-api alembic upgrade head

# Rollback
docker exec -it content-api alembic downgrade -1

# Check current version
docker exec -it content-api alembic current
```

---

## Troubleshooting

### Content API Can't Connect to PostgreSQL

**Symptom:** `could not connect to server: Connection refused`

**Solution:**
```bash
# 1. Check if postgres container is running
docker ps | grep postgres

# 2. If not running, start syllabus services
cd /Users/lijojose/work/tulio-academy/syllabus
docker-compose up -d postgres

# 3. Verify content_db exists
docker exec -it postgres psql -U postgres -c "\l"

# 4. If content_db doesn't exist
cd /Users/lijojose/work/tulio-academy/content
./scripts/init-content-db.sh
```

### Network Not Found Error

**Symptom:** `network tulio-academy not found`

**Solution:**
```bash
# The network is created by syllabus docker-compose
# Start syllabus first
cd /Users/lijojose/work/tulio-academy/syllabus
docker-compose up -d

# This creates the network, then start content
cd /Users/lijojose/work/tulio-academy/content
docker-compose up -d
```

### Port Already in Use

**Symptom:** `port 8001 already allocated`

**Solution:**
```bash
# Check what's using the port
lsof -i :8001

# Stop the content service if running
docker-compose down

# Or change the port in docker-compose.yml
# ports:
#   - "8002:8001"  # Use 8002 externally instead
```

### Can't Access Qdrant

**Symptom:** `Connection refused` to qdrant:6333

**Solution:**
```bash
# Check if qdrant is running (from syllabus)
docker ps | grep qdrant

# If not running, start it
cd /Users/lijojose/work/tulio-academy/syllabus
docker-compose up -d qdrant

# Verify it's accessible
curl http://localhost:6333/collections
```

---

## Resource Usage

### Before (Separate Instances)
```
content-postgres: ~200MB RAM
syllabus-postgres: ~200MB RAM
content-qdrant: ~100MB RAM
syllabus-qdrant: ~100MB RAM
Total: ~600MB
```

### After (Shared Infrastructure)
```
postgres (both DBs): ~220MB RAM
qdrant (both collections): ~120MB RAM
Total: ~340MB RAM
Savings: ~260MB (43% reduction)
```

---

## Backup and Maintenance

### Backup Content Database

```bash
# Backup content_db only
docker exec postgres pg_dump -U postgres content_db > backup_content_$(date +%Y%m%d).sql

# Restore
docker exec -i postgres psql -U postgres content_db < backup_content_20251030.sql
```

### Backup All Databases

```bash
# Backup everything
docker exec postgres pg_dumpall -U postgres > backup_all_$(date +%Y%m%d).sql
```

### Reset Content Database

```bash
# Drop and recreate (WARNING: destroys all content data)
docker exec -i postgres psql -U postgres -c "DROP DATABASE content_db;"
docker exec -i postgres psql -U postgres -c "CREATE DATABASE content_db;"

# Run migrations
docker exec -it content-api alembic upgrade head
```

---

## Production Considerations

### For Production Deployment

1. **Separate PostgreSQL instances** - Consider separate for better isolation
2. **Connection pooling** - Use pgbouncer for high traffic
3. **Separate Qdrant** - If vector workload is heavy
4. **Monitoring** - Add Prometheus/Grafana for both services
5. **Backups** - Automated daily backups with retention policy

### Environment Variables for Production

```bash
# Use stronger passwords
POSTGRES_PASSWORD=<strong-random-password>

# Production URLs
DATABASE_URL=postgresql://postgres:${POSTGRES_PASSWORD}@postgres-prod:5432/content_db
QDRANT_URL=http://qdrant-prod:6333

# Resource limits in docker-compose
deploy:
  resources:
    limits:
      cpus: '2'
      memory: 2G
```

---

## Summary

✅ **What's Shared:**
- PostgreSQL instance (separate databases)
- Qdrant instance (separate collections)
- Docker network

✅ **What's Separate:**
- Application code and containers
- API endpoints (8000 vs 8001)
- Database schemas (syllabus_db vs content_db)
- Qdrant collections (syllabus vs content_items)

✅ **Benefits:**
- Lower resource usage (~43% reduction)
- Simpler deployment
- Same isolation and security
- Easier local development

---

**Next:** See [GET_STARTED.md](./GET_STARTED.md) for development workflow
