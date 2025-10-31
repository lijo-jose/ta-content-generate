# Setup Scripts

Quick reference for setup and management scripts.

## 🚀 Quick Start

### Complete Setup (Recommended)

Run everything in one command:

```bash
./scripts/setup-all.sh
```

This will:
1. Check prerequisites (Docker, Docker Compose)
2. Verify environment configuration
3. Start all services (Postgres, Qdrant, Syllabus, Content)
4. Initialize content_db database
5. Run migrations
6. Verify everything is working

### Manual Setup

If you prefer step-by-step:

```bash
# 1. Start services
docker-compose up -d

# 2. Initialize content database
./scripts/init-content-db.sh

# 3. Run migrations
./scripts/run-migrations.sh
```

## 📝 Available Scripts

### `setup-all.sh`
**Purpose:** Complete automated setup  
**When to use:** First time setup or fresh start  
**What it does:**
- Checks prerequisites
- Creates .env if missing
- Starts all Docker services
- Creates content_db database
- Runs Alembic migrations
- Verifies health of all services

```bash
./scripts/setup-all.sh
```

### `init-content-db.sh`
**Purpose:** Initialize content_db database  
**When to use:** First time or after database reset  
**Prerequisites:** PostgreSQL container must be running  
**What it does:**
- Creates content_db database in shared PostgreSQL
- Verifies database creation
- Shows database info

```bash
./scripts/init-content-db.sh
```

### `run-migrations.sh`
**Purpose:** Run Alembic database migrations  
**When to use:** 
- After init-content-db.sh
- After model changes
- To update schema

**Prerequisites:** 
- content_db must exist
- content-backend container must be running

**What it does:**
- Creates initial migration if needed
- Runs `alembic upgrade head`
- Shows created tables

```bash
./scripts/run-migrations.sh
```

### `check-status.sh`
**Purpose:** Check health of all services  
**When to use:** Anytime to verify system status  
**What it does:**
- Checks Docker is running
- Lists running containers
- Shows service health

```bash
./scripts/check-status.sh
```

## 🔧 Common Tasks

### First Time Setup

```bash
# 1. Clone and navigate to project
cd /Users/lijojose/work/tulio-academy/content

# 2. Create .env file
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY

# 3. Run complete setup
./scripts/setup-all.sh
```

### Start Services

```bash
# Start all services
docker-compose up -d

# Start specific service
docker-compose up -d content-backend

# Start with logs visible
docker-compose up
```

### Stop Services

```bash
# Stop all services
docker-compose down

# Stop but keep volumes
docker-compose stop

# Stop specific service
docker-compose stop content-backend
```

### View Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f content-backend
docker-compose logs -f syllabus_backend

# Last 100 lines
docker-compose logs --tail=100 content-backend
```

### Database Operations

```bash
# Connect to content_db
docker exec -it syllabus_postgres psql -U syllabus -d content_db

# Connect to syllabus DB
docker exec -it syllabus_postgres psql -U syllabus -d syllabus

# List tables in content_db
docker exec syllabus_postgres psql -U syllabus -d content_db -c "\dt"

# Run SQL query
docker exec syllabus_postgres psql -U syllabus -d content_db -c "SELECT * FROM content_items LIMIT 5;"
```

### Migrations

```bash
# Create new migration
docker exec content_backend alembic revision --autogenerate -m "description"

# Run migrations
./scripts/run-migrations.sh

# Or manually
docker exec content_backend alembic upgrade head

# Rollback one migration
docker exec content_backend alembic downgrade -1

# Check current version
docker exec content_backend alembic current

# Show migration history
docker exec content_backend alembic history
```

### Reset Database

```bash
# Stop services
docker-compose down

# Remove volumes (WARNING: destroys all data)
docker volume rm content_data_postgres

# Or remove just content_db
docker exec syllabus_postgres psql -U syllabus -c "DROP DATABASE content_db;"

# Start services and reinitialize
docker-compose up -d
./scripts/init-content-db.sh
./scripts/run-migrations.sh
```

### Rebuild Services

```bash
# Rebuild content backend
docker-compose build content-backend

# Rebuild and restart
docker-compose up -d --build content-backend

# Rebuild all
docker-compose build
```

## 🐛 Troubleshooting

### "PostgreSQL container not running"

```bash
# Start PostgreSQL
docker-compose up -d postgres

# Check if it's healthy
docker exec syllabus_postgres pg_isready -U syllabus
```

### "content_db already exists" error during setup

This is normal! The script handles this gracefully.

### "No such container: content_backend"

```bash
# Start the content backend
docker-compose up -d content-backend

# Check if it's running
docker ps | grep content_backend
```

### Content backend won't start

```bash
# Check logs
docker-compose logs content-backend

# Common issues:
# - Database connection failed: Check content_db exists
# - Port 8001 in use: Check if another service is using it
# - Environment variables: Check .env file
```

### Migrations fail

```bash
# Check database connection
docker exec syllabus_postgres psql -U syllabus -d content_db -c "SELECT 1;"

# Check if content_db exists
docker exec syllabus_postgres psql -U syllabus -c "\l"

# Check content-backend logs
docker-compose logs content-backend

# Try manually
docker exec -it content_backend alembic upgrade head
```

### Can't connect to API

```bash
# Check if container is running
docker ps | grep content_backend

# Check logs for errors
docker-compose logs content-backend

# Check health endpoint
curl http://localhost:8001/health

# Check if port is accessible
lsof -i :8001
```

## 📊 Health Checks

### Quick Health Check

```bash
# Content API
curl http://localhost:8001/health

# Syllabus API
curl http://localhost:8000/health

# Qdrant
curl http://localhost:6333/healthz

# PostgreSQL
docker exec syllabus_postgres pg_isready -U syllabus
```

### Full Status Check

```bash
./scripts/check-status.sh
```

### API Documentation

- Content API: http://localhost:8001/docs
- Syllabus API: http://localhost:8000/docs

## 🔄 Development Workflow

### Typical Development Session

```bash
# 1. Start services (if not running)
docker-compose up -d

# 2. Watch logs
docker-compose logs -f content-backend

# 3. Make code changes
# (auto-reload enabled, changes apply immediately)

# 4. If you change models:
docker exec content_backend alembic revision --autogenerate -m "your changes"
docker exec content_backend alembic upgrade head

# 5. Test your changes
curl http://localhost:8001/api/v1/content

# 6. Stop when done
docker-compose down
```

### Working with Models

```bash
# 1. Edit backend/app/models/content.py

# 2. Create migration
docker exec content_backend alembic revision --autogenerate -m "add new field"

# 3. Review migration
cat backend/alembic/versions/*_add_new_field.py

# 4. Apply migration
docker exec content_backend alembic upgrade head

# 5. Verify in database
docker exec syllabus_postgres psql -U syllabus -d content_db -c "\d content_items"
```

## 📚 Additional Resources

- [Main README](../README.md)
- [Docker Compose Reference](../docker-compose.yml)
- [Backend Documentation](../backend/README.md)
- [API Documentation](http://localhost:8001/docs) (when running)

## 🆘 Getting Help

If you encounter issues:

1. Check logs: `docker-compose logs -f`
2. Run status check: `./scripts/check-status.sh`
3. Verify environment: `cat .env`
4. Check Docker: `docker ps -a`
5. Review documentation in `docs/` folder
