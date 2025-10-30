# All-in-One Docker Compose Setup

This docker-compose.yml now includes **all services** for the Tulio Academy platform:
- ✅ PostgreSQL (latest) - Shared database for both services
- ✅ Qdrant - Shared vector database
- ✅ Syllabus API (port 8000)
- ✅ Content API (port 8001)

---

## 🚀 Quick Start

### Step 1: Start All Services

```bash
cd /Users/lijojose/work/tulio-academy/content

# Create .env file if you haven't already
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY

# Start all services
docker-compose up -d
```

This will start:
- `postgres` - PostgreSQL database
- `qdrant` - Vector database
- `syllabus-api` - Syllabus microservice (port 8000)
- `content-api` - Content generator (port 8001)

### Step 2: Initialize Databases

```bash
# Create both databases in PostgreSQL
./scripts/init-databases.sh
```

This creates:
- `syllabus_db` - For syllabus data
- `content_db` - For content generator data

### Step 3: Run Migrations

```bash
# Content migrations
docker exec -it content-api alembic upgrade head

# Syllabus migrations (if needed)
# docker exec -it syllabus-api alembic upgrade head
```

### Step 4: Verify

```bash
# Check all services
docker-compose ps

# Test syllabus API
curl http://localhost:8000/health

# Test content API
curl http://localhost:8001/health

# View API documentation
open http://localhost:8000/docs  # Syllabus
open http://localhost:8001/docs  # Content
```

---

## 📦 Services Overview

| Service | Port | URL | Purpose |
|---------|------|-----|---------|
| PostgreSQL | 5432 | - | Shared database (2 databases) |
| Qdrant | 6333, 6334 | http://localhost:6333/dashboard | Vector database |
| Syllabus API | 8000 | http://localhost:8000 | Syllabus management |
| Content API | 8001 | http://localhost:8001 | Content generation |

---

## 🎯 Common Commands

### Start/Stop Services

```bash
# Start all services
docker-compose up -d

# Start specific service
docker-compose up -d content-api

# Stop all services
docker-compose down

# Stop and remove volumes (⚠️ deletes all data)
docker-compose down -v

# Restart a service
docker-compose restart content-api
```

### View Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f content-api
docker-compose logs -f syllabus-api
docker-compose logs -f postgres

# Last 100 lines
docker-compose logs --tail=100
```

### Database Access

```bash
# Connect to PostgreSQL
docker exec -it postgres psql -U postgres

# List databases
docker exec -it postgres psql -U postgres -c "\l"

# Connect to content_db
docker exec -it postgres psql -U postgres -d content_db

# Connect to syllabus_db
docker exec -it postgres psql -U postgres -d syllabus_db

# View tables in content_db
docker exec -it postgres psql -U postgres -d content_db -c "\dt"
```

### Qdrant Access

```bash
# Web UI
open http://localhost:6333/dashboard

# List collections
curl http://localhost:6333/collections

# Check content collection
curl http://localhost:6333/collections/content_items

# Check syllabus collection
curl http://localhost:6333/collections/syllabus
```

---

## 🔧 Development Workflow

### Working on Content Service

```bash
# 1. Ensure all services are running
docker-compose ps

# 2. Make changes to backend/app/
# (Hot reload is enabled)

# 3. Watch logs
docker-compose logs -f content-api

# 4. Run migrations if schema changed
docker exec -it content-api alembic revision --autogenerate -m "description"
docker exec -it content-api alembic upgrade head

# 5. Test
curl http://localhost:8001/api/v1/content
```

### Working on Syllabus Service

```bash
# 1. Make changes to ../syllabus/app/
# (Hot reload is enabled)

# 2. Watch logs
docker-compose logs -f syllabus-api

# 3. Test
curl http://localhost:8000/api/v1/grades
```

---

## 🗄️ Database Structure

```
PostgreSQL (postgres:5432)
├── syllabus_db
│   ├── grades
│   ├── subjects
│   ├── chapters
│   └── topics
│
└── content_db
    ├── content_items
    ├── content_versions
    ├── generation_requests
    └── generation_metrics
```

```
Qdrant (qdrant:6333)
├── syllabus (collection)
│   └── Topic embeddings
│
└── content_items (collection)
    └── Generated content embeddings
```

---

## 🐛 Troubleshooting

### Port Already in Use

```bash
# Check what's using the port
lsof -i :8000
lsof -i :8001
lsof -i :5432

# Kill the process or change port in docker-compose.yml
```

### Cannot Connect to Database

```bash
# 1. Check if postgres is running
docker ps | grep postgres

# 2. Check if databases exist
docker exec -it postgres psql -U postgres -c "\l"

# 3. Recreate databases
./scripts/init-databases.sh
```

### Build Errors

```bash
# Rebuild without cache
docker-compose build --no-cache

# Remove old images and rebuild
docker-compose down
docker system prune -a
docker-compose up -d --build
```

### Reset Everything

```bash
# ⚠️ This deletes all data!
docker-compose down -v
docker system prune -a
./scripts/init-databases.sh
docker-compose up -d
```

---

## 📊 Resource Usage

Approximate memory usage:
- PostgreSQL: ~220 MB
- Qdrant: ~120 MB
- Syllabus API: ~50 MB
- Content API: ~50 MB
- **Total: ~440 MB**

---

## 🚀 Production Considerations

For production deployment, consider:

1. **Use environment-specific files**
   ```bash
   docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
   ```

2. **Separate databases** - Use managed PostgreSQL (RDS, Cloud SQL)
3. **Secrets management** - Use Docker secrets or vault
4. **Resource limits** - Add CPU/memory limits
5. **Monitoring** - Add Prometheus/Grafana
6. **Backups** - Automated daily backups
7. **SSL/TLS** - Enable for all connections
8. **Load balancing** - Use nginx or cloud load balancer

---

## 📝 Notes

- **Hot reload** is enabled for both services (mounts source code)
- **PostgreSQL latest** uses the newest stable version
- **Shared network** allows inter-service communication
- **Health checks** ensure services start in correct order
- **Volumes** persist data between restarts

---

## 🔗 Related Documentation

- [SHARED_INFRASTRUCTURE.md](./SHARED_INFRASTRUCTURE.md) - Detailed infrastructure guide
- [GET_STARTED.md](./GET_STARTED.md) - Quick start guide
- [IMPLEMENTATION_PLAN.md](./IMPLEMENTATION_PLAN.md) - Full implementation details

---

**Last Updated:** October 30, 2025
