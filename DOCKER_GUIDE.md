# Docker Compose Setup Guide

This guide explains how to run the Content Generation System with Docker Compose.

## Services Overview

The `docker-compose.yml` file defines 6 services:

1. **postgres** (Port 5432) - PostgreSQL 17 database
   - Databases: `syllabus`, `content_db`
   
2. **qdrant** (Port 6333, 6334) - Vector database for semantic search
   - Collections: `syllabus`, `content_items`
   
3. **backend** (Port 8000) - Syllabus FastAPI backend
   
4. **content-backend** (Port 8001) - Content Generation FastAPI backend
   
5. **frontend** (Port 3000) - Syllabus Next.js UI
   
6. **content-frontend** (Port 3001) - Content Generator Next.js UI

## Quick Start

### 1. Prerequisites

- Docker and Docker Compose installed
- OpenAI API key

### 2. Setup Environment

```bash
# Copy example environment file
cp .env.example .env

# Edit .env and add your OpenAI API key
# OPENAI_API_KEY=sk-...
```

### 3. Start All Services

```bash
# Start all services in detached mode
docker-compose up -d

# Check status
docker-compose ps

# View logs
docker-compose logs -f
```

### 4. Initialize Databases

```bash
# Initialize content database
./scripts/init-content-db.sh

# Run migrations
./scripts/run-migrations.sh
```

### 5. Access the Applications

- **Content Generator UI**: http://localhost:3001
- **Content API Docs**: http://localhost:8001/docs
- **Syllabus UI**: http://localhost:3000
- **Qdrant Dashboard**: http://localhost:6333/dashboard

## Running Specific Services

### Content Generation Only

To run just the content generation system (without syllabus):

```bash
docker-compose up -d postgres qdrant content-backend content-frontend
```

This starts:
- PostgreSQL (shared database)
- Qdrant (shared vector DB)
- Content Backend API
- Content Frontend UI

### Syllabus Only

To run just the syllabus system:

```bash
docker-compose up -d postgres qdrant backend frontend
```

## Managing Services

### Stop Services

```bash
# Stop all services
docker-compose down

# Stop and remove volumes (WARNING: deletes all data)
docker-compose down -v
```

### Restart Services

```bash
# Restart all services
docker-compose restart

# Restart specific service
docker-compose restart content-backend
```

### View Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f content-backend

# Last 100 lines
docker-compose logs --tail=100 content-frontend
```

### Rebuild Services

After code changes:

```bash
# Rebuild and restart specific service
docker-compose up -d --build content-backend

# Rebuild all services
docker-compose up -d --build
```

## Service Health Checks

### Check Backend Health

```bash
# Content backend
curl http://localhost:8001/health

# Syllabus backend
curl http://localhost:8000/health
```

### Check Database Connection

```bash
# Connect to PostgreSQL
docker-compose exec postgres psql -U syllabus -d content_db

# List databases
\l

# List tables in content_db
\c content_db
\dt
```

### Check Qdrant

```bash
# Check collections
curl http://localhost:6333/collections

# Check content_items collection
curl http://localhost:6333/collections/content_items
```

## Development Workflow

### Frontend Development

The frontend services use volume mounts for hot-reloading:

```bash
# Make changes to frontend code
# Changes are automatically reflected in the container

# If you need to reinstall dependencies:
docker-compose exec content-frontend npm install

# Restart to apply package.json changes:
docker-compose restart content-frontend
```

### Backend Development

Backend services also use volume mounts:

```bash
# Changes to Python code trigger auto-reload (FastAPI --reload flag)

# If you add new dependencies to requirements.txt:
docker-compose up -d --build content-backend
```

### Database Migrations

After modifying database models:

```bash
# Generate new migration
docker-compose exec content-backend alembic revision --autogenerate -m "description"

# Apply migrations
docker-compose exec content-backend alembic upgrade head

# Or use the script:
./scripts/run-migrations.sh
```

## Troubleshooting

### Port Already in Use

If you see "port already allocated" errors:

```bash
# Check what's using the port
lsof -i :3001

# Change the port mapping in docker-compose.yml
# For example, change "3001:3001" to "3002:3001"
```

### Database Connection Issues

```bash
# Check if PostgreSQL is running
docker-compose ps postgres

# Check PostgreSQL logs
docker-compose logs postgres

# Verify database exists
docker-compose exec postgres psql -U syllabus -l
```

### Frontend Build Errors

```bash
# Clear Next.js cache
docker-compose exec content-frontend rm -rf .next

# Rebuild node_modules
docker-compose down
docker volume rm content_frontend_node_modules
docker-compose up -d --build content-frontend
```

### Backend Module Errors

```bash
# Rebuild backend container
docker-compose up -d --build content-backend

# Check Python environment
docker-compose exec content-backend pip list
```

## Environment Variables

### Frontend Environment Variables

Set in `docker-compose.yml` under `content-frontend` service:

- `NEXT_PUBLIC_CONTENT_API_URL` - Backend API URL
- `NODE_ENV` - Environment (development/production)
- `PORT` - Port to run on (default: 3001)

### Backend Environment Variables

Set in `docker-compose.yml` under `content-backend` service:

- `DATABASE_URL` - PostgreSQL connection string
- `QDRANT_URL` - Qdrant connection URL
- `OPENAI_API_KEY` - OpenAI API key (from .env)
- `ENVIRONMENT` - Environment (development/production)
- `LOG_LEVEL` - Logging level (INFO/DEBUG/ERROR)

## Production Deployment

For production deployment:

1. Update Dockerfiles to use production images
2. Set `NODE_ENV=production` and `ENVIRONMENT=production`
3. Use proper secrets management (not .env files)
4. Use external managed databases
5. Add reverse proxy (nginx/traefik)
6. Enable HTTPS
7. Set up monitoring and logging

See the main README for production deployment guidelines.

## Data Persistence

All data is stored in local volumes under `../data/`:

```
data/
├── postgres/     # PostgreSQL data
└── qdrant/       # Qdrant vector data
```

To backup:

```bash
# Backup PostgreSQL
docker-compose exec postgres pg_dump -U syllabus content_db > backup.sql

# Backup is automatic via volume mounts
# Simply copy the ../data/ directory
```

## Network

All services communicate via the `syllabus_network` bridge network:

- Services can reference each other by service name
- Example: `http://content-backend:8001` from frontend
- Example: `postgresql://postgres:5432` from backend

## Additional Resources

- [Backend README](./backend/README.md) - Backend API documentation
- [Frontend README](./frontend/README.md) - Frontend component guide
- [Scripts README](./scripts/README.md) - Automation scripts guide
- [Main README](./README.md) - Project overview
