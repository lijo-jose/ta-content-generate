# Modular Architecture: Content Generator as Independent Application

**Date:** October 30, 2025  
**Approach:** Microservices Architecture with Service-to-Service Communication

---

## 🎯 Vision: Modular Independence

The content generator will be **completely independent** from the syllabus system, communicating only through well-defined APIs. This enables:

- **Independent deployment** - Deploy, scale, and update without affecting syllabus
- **Technology flexibility** - Use different tech stacks if needed
- **Team autonomy** - Different teams can own different services
- **Failure isolation** - Issues in one service don't crash others
- **Horizontal scaling** - Scale content generation independently based on demand

---

## 🏗️ Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                         CLIENT APPLICATIONS                          │
│                    (React App with ContentRenderer)                  │
└──────────────────┬────────────────────────┬─────────────────────────┘
                   │                        │
                   │ REST API               │ REST API
                   ▼                        ▼
┌──────────────────────────────┐  ┌─────────────────────────────────┐
│   SYLLABUS MICROSERVICE      │  │   CONTENT MICROSERVICE          │
│   (Port 8000)                │  │   (Port 8001)                   │
│                              │  │                                 │
│  FastAPI Backend             │  │  FastAPI Backend                │
│  ┌────────────────────────┐  │  │  ┌───────────────────────────┐ │
│  │ Syllabus Management    │  │  │  │ Content Generation        │ │
│  │ - Grades              │  │  │  │ - LLM Integration         │ │
│  │ - Subjects            │  │  │  │ - Content Validation      │ │
│  │ - Chapters            │  │  │  │ - Quality Scoring         │ │
│  │ - Topics              │  │  │  │ - Version Management      │ │
│  └────────────────────────┘  │  │  └───────────────────────────┘ │
│                              │  │                                 │
│  ┌────────────────────────┐  │  │  ┌───────────────────────────┐ │
│  │ API Endpoints          │  │  │  │ API Endpoints             │ │
│  │ /api/v1/grades        │  │  │  │ /api/v1/content/generate  │ │
│  │ /api/v1/subjects      │  │  │  │ /api/v1/content/{id}      │ │
│  │ /api/v1/chapters      │  │  │  │ /api/v1/content/search    │ │
│  │ /api/v1/topics        │◄─┼──┼──│ Calls Syllabus API        │ │
│  └────────────────────────┘  │  │  └───────────────────────────┘ │
└──────────────┬───────────────┘  └──────────────┬──────────────────┘
               │                                 │
               ▼                                 ▼
┌──────────────────────────────┐  ┌─────────────────────────────────┐
│  SYLLABUS DATABASE           │  │  CONTENT DATABASE               │
│  (PostgreSQL)                │  │  (PostgreSQL)                   │
│                              │  │                                 │
│  - grades                    │  │  - content_items                │
│  - subjects                  │  │  - content_versions             │
│  - chapters                  │  │  - generation_requests          │
│  - topics                    │  │  - generation_metrics           │
│  - syllabus_vectors (Qdrant) │  │  - content_vectors (Qdrant)     │
└──────────────────────────────┘  └─────────────────────────────────┘
```

---

## 🔄 Service Communication Flow

### Scenario 1: Generate Content for a Topic

```
1. User Request
   ↓
   POST /api/v1/content/generate
   {
     "grade": "Grade 10",
     "subject": "Mathematics", 
     "chapter": "Algebra",
     "topic": "Linear Equations",
     "content_type": "short_notes",
     "difficulty_level": "intermediate"
   }

2. Content Service receives request
   ↓
   
3. Content Service calls Syllabus Service
   ↓
   GET http://syllabus-api:8000/api/v1/topics/search?
       grade=Grade%2010&
       subject=Mathematics&
       chapter=Algebra&
       topic=Linear%20Equations
   
   Response:
   {
     "topic_id": "uuid-123",
     "topic_name": "Linear Equations",
     "description": "...",
     "learning_objectives": [...],
     "chapter_id": "uuid-456",
     "subject_id": "uuid-789",
     "grade_id": "uuid-012"
   }

4. Content Service generates content using LLM
   ↓
   - Uses topic details in prompt
   - Generates ContentRenderer-compatible JSON
   - Validates format
   - Calculates quality score
   
5. Content Service stores in its database
   ↓
   - content_items table (metadata + content)
   - generation_requests table (tracking)
   - Qdrant content_items collection (vectors)
   
6. Return generated content
   ↓
   Response:
   {
     "content_id": "content-uuid",
     "topic_id": "uuid-123",
     "content_type": "short_notes",
     "content_blocks": [...],
     "quality_score": 0.92
   }
```

---

## 📊 Input Parameters & Syllabus Integration

### Content Generation Input

The content generator accepts **flexible inputs**:

```typescript
interface ContentGenerationRequest {
  // Option 1: Direct topic reference (if already known)
  topic_id?: string;
  
  // Option 2: Hierarchical search parameters
  grade?: string;
  subject?: string;
  chapter?: string;
  topic?: string;
  
  // Content parameters
  content_type: 'short_notes' | 'detailed_description' | 'quick_reference' 
                | 'qa_pair' | 'problem' | 'flashcard';
  difficulty_level?: 'beginner' | 'intermediate' | 'advanced';
  target_audience?: string;
  
  // Optional customization
  custom_instructions?: string;
  word_count?: number;
}
```

### Syllabus Microservice API Contract

The content service expects these endpoints from the syllabus service:

```typescript
// Get topic by ID
GET /api/v1/topics/{topic_id}
Response: {
  id: string;
  name: string;
  description: string;
  learning_objectives: string[];
  prerequisites: string[];
  difficulty_level: string;
  
  // Hierarchical context
  chapter_id: string;
  chapter_name: string;
  subject_id: string;
  subject_name: string;
  grade_id: string;
  grade_name: string;
}

// Search topics by hierarchy
GET /api/v1/topics/search?grade=X&subject=Y&chapter=Z&topic=W
Response: {
  topics: Topic[];
  total: number;
}
```

---

## 🗄️ Database Independence

### Separate Databases Approach

**Why Separate?**
- ✅ True independence - no shared database coupling
- ✅ Different scaling needs
- ✅ Different backup/recovery strategies
- ✅ Clear ownership boundaries
- ✅ Technology flexibility (could use different databases)

```yaml
# Docker Compose Structure

services:
  # Syllabus Microservice
  syllabus-postgres:
    image: postgres:15
    environment:
      POSTGRES_DB: syllabus_db
    ports:
      - "5432:5432"
      
  syllabus-api:
    build: ./syllabus
    environment:
      DATABASE_URL: postgresql://user:pass@syllabus-postgres:5432/syllabus_db
    ports:
      - "8000:8000"
  
  # Content Microservice  
  content-postgres:
    image: postgres:15
    environment:
      POSTGRES_DB: content_db
    ports:
      - "5433:5432"  # Different host port
      
  content-api:
    build: ./content
    environment:
      DATABASE_URL: postgresql://user:pass@content-postgres:5432/content_db
      SYLLABUS_API_URL: http://syllabus-api:8000
    ports:
      - "8001:8001"
  
  # Shared Qdrant (optional: could also be separate)
  qdrant:
    image: qdrant/qdrant
    ports:
      - "6333:6333"
```

### Alternative: Shared Database with Separate Schemas

If you prefer shared infrastructure:

```sql
-- In same PostgreSQL instance

CREATE SCHEMA syllabus;
CREATE SCHEMA content;

-- Syllabus tables in syllabus schema
CREATE TABLE syllabus.grades (...);
CREATE TABLE syllabus.topics (...);

-- Content tables in content schema
CREATE TABLE content.content_items (...);
CREATE TABLE content.generation_requests (...);

-- Each service connects to its own schema
-- No cross-schema foreign keys = logical separation
```

---

## 🔌 API Integration Patterns

### Pattern 1: REST API Calls (Recommended)

```python
# content-service/services/syllabus_client.py

import httpx
from typing import Optional, Dict

class SyllabusClient:
    def __init__(self, base_url: str):
        self.base_url = base_url
        self.client = httpx.AsyncClient(timeout=10.0)
    
    async def get_topic_by_id(self, topic_id: str) -> Optional[Dict]:
        """Fetch topic details from syllabus service"""
        try:
            response = await self.client.get(
                f"{self.base_url}/api/v1/topics/{topic_id}"
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            logger.error(f"Failed to fetch topic {topic_id}: {e}")
            return None
    
    async def search_topics(
        self, 
        grade: str,
        subject: str,
        chapter: str,
        topic: str
    ) -> Optional[Dict]:
        """Search for topics using hierarchy"""
        params = {
            "grade": grade,
            "subject": subject,
            "chapter": chapter,
            "topic": topic
        }
        try:
            response = await self.client.get(
                f"{self.base_url}/api/v1/topics/search",
                params=params
            )
            response.raise_for_status()
            data = response.json()
            return data["topics"][0] if data["topics"] else None
        except httpx.HTTPError as e:
            logger.error(f"Failed to search topics: {e}")
            return None
```

### Pattern 2: Event-Driven (Future Enhancement)

For real-time updates:

```python
# When syllabus service updates a topic, publish event
{
  "event": "topic.updated",
  "topic_id": "uuid-123",
  "changes": {
    "description": "new description",
    "learning_objectives": [...]
  }
}

# Content service subscribes and can:
# - Mark related content for review
# - Trigger regeneration
# - Update cached topic data
```

---

## 📦 Project Structure

### Content Service Directory Structure

```
content/
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
├── .env.example
├── README.md
├── MODULAR_ARCHITECTURE.md  (this file)
│
├── alembic/                 # Database migrations
│   ├── versions/
│   └── env.py
│
├── app/
│   ├── __init__.py
│   ├── main.py             # FastAPI app
│   ├── config.py           # Configuration
│   │
│   ├── api/                # API layer
│   │   ├── v1/
│   │   │   ├── endpoints/
│   │   │   │   ├── content.py      # Content CRUD
│   │   │   │   ├── generation.py   # Generation endpoints
│   │   │   │   ├── search.py       # Search endpoints
│   │   │   │   └── metrics.py      # Analytics endpoints
│   │   │   └── router.py
│   │   └── dependencies.py
│   │
│   ├── services/           # Business logic
│   │   ├── llm_service.py          # OpenAI integration
│   │   ├── validation_service.py   # Content validation
│   │   ├── embedding_service.py    # Vector embeddings
│   │   ├── qdrant_service.py       # Qdrant operations
│   │   ├── syllabus_client.py      # Syllabus API client
│   │   └── metrics_service.py      # Analytics
│   │
│   ├── models/             # Database models
│   │   ├── content_item.py
│   │   ├── content_version.py
│   │   ├── generation_request.py
│   │   └── generation_metrics.py
│   │
│   ├── schemas/            # Pydantic schemas
│   │   ├── content.py
│   │   ├── generation.py
│   │   └── syllabus.py    # Syllabus API response schemas
│   │
│   ├── prompts/            # LLM prompts
│   │   ├── short_notes.py
│   │   ├── detailed_description.py
│   │   ├── qa_pair.py
│   │   └── templates.py
│   │
│   └── utils/
│       ├── validators.py   # Content format validators
│       └── quality_scorer.py
│
└── tests/
    ├── unit/
    ├── integration/
    └── fixtures/
```

---

## 🚀 Implementation Steps

### Phase 1: Setup Independent Service (Week 1)

**1.1 Project Initialization**
```bash
# Create new directory
mkdir content
cd content

# Initialize Python project
python -m venv venv
source venv/bin/activate
pip install fastapi uvicorn sqlalchemy alembic pydantic

# Create basic structure
mkdir -p app/{api/v1/endpoints,services,models,schemas,prompts,utils}
touch app/__init__.py app/main.py app/config.py
```

**1.2 Docker Setup**
```yaml
# docker-compose.yml
version: '3.8'

services:
  content-postgres:
    image: postgres:15
    environment:
      POSTGRES_DB: content_db
      POSTGRES_USER: content_user
      POSTGRES_PASSWORD: content_pass
    volumes:
      - content_postgres_data:/var/lib/postgresql/data
    ports:
      - "5433:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U content_user -d content_db"]
      interval: 10s
      timeout: 5s
      retries: 5

  content-api:
    build: .
    environment:
      DATABASE_URL: postgresql://content_user:content_pass@content-postgres:5432/content_db
      SYLLABUS_API_URL: http://host.docker.internal:8000  # Or actual URL
      OPENAI_API_KEY: ${OPENAI_API_KEY}
      QDRANT_URL: http://qdrant:6333
    ports:
      - "8001:8001"
    depends_on:
      content-postgres:
        condition: service_healthy
    volumes:
      - ./app:/app/app
    command: uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload

  qdrant:
    image: qdrant/qdrant:latest
    ports:
      - "6333:6333"
    volumes:
      - content_qdrant_data:/qdrant/storage

volumes:
  content_postgres_data:
  content_qdrant_data:
```

**1.3 Configuration**
```python
# app/config.py
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Service config
    SERVICE_NAME: str = "content-generator"
    SERVICE_VERSION: str = "1.0.0"
    
    # Database
    DATABASE_URL: str
    
    # External services
    SYLLABUS_API_URL: str
    QDRANT_URL: str = "http://localhost:6333"
    
    # OpenAI
    OPENAI_API_KEY: str
    OPENAI_MODEL_SHORT_NOTES: str = "gpt-4o-mini"
    OPENAI_MODEL_DETAILED: str = "gpt-4o"
    OPENAI_DEFAULT_MODEL: str = "gpt-4o-mini"
    
    # Timeouts
    SYLLABUS_API_TIMEOUT: int = 10  # seconds
    OPENAI_TIMEOUT: int = 60
    
    class Config:
        env_file = ".env"

settings = Settings()
```

### Phase 2: Syllabus Client Integration (Week 1)

```python
# app/services/syllabus_client.py

import httpx
from typing import Optional, Dict, List
from app.config import settings
import logging

logger = logging.getLogger(__name__)

class SyllabusClient:
    """Client for communicating with Syllabus microservice"""
    
    def __init__(self):
        self.base_url = settings.SYLLABUS_API_URL
        self.timeout = settings.SYLLABUS_API_TIMEOUT
        
    async def get_topic_details(
        self, 
        topic_id: Optional[str] = None,
        grade: Optional[str] = None,
        subject: Optional[str] = None,
        chapter: Optional[str] = None,
        topic: Optional[str] = None
    ) -> Optional[Dict]:
        """
        Get topic details either by ID or by hierarchical search
        
        Args:
            topic_id: Direct topic UUID
            grade, subject, chapter, topic: Hierarchical search params
            
        Returns:
            Topic details with full hierarchy context
        """
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                # Option 1: Direct ID lookup
                if topic_id:
                    response = await client.get(
                        f"{self.base_url}/api/v1/topics/{topic_id}"
                    )
                    response.raise_for_status()
                    return response.json()
                
                # Option 2: Hierarchical search
                elif all([grade, subject, chapter, topic]):
                    params = {
                        "grade": grade,
                        "subject": subject,
                        "chapter": chapter,
                        "topic": topic
                    }
                    response = await client.get(
                        f"{self.base_url}/api/v1/topics/search",
                        params=params
                    )
                    response.raise_for_status()
                    data = response.json()
                    
                    if not data.get("topics"):
                        logger.warning(f"No topic found for {params}")
                        return None
                        
                    return data["topics"][0]
                
                else:
                    raise ValueError(
                        "Either topic_id or full hierarchy (grade, subject, chapter, topic) required"
                    )
                    
            except httpx.HTTPStatusError as e:
                logger.error(f"HTTP error from syllabus API: {e}")
                raise
            except httpx.RequestError as e:
                logger.error(f"Request error to syllabus API: {e}")
                raise
            except Exception as e:
                logger.error(f"Unexpected error: {e}")
                raise
    
    async def validate_topic_exists(self, topic_id: str) -> bool:
        """Check if topic exists in syllabus"""
        try:
            topic = await self.get_topic_details(topic_id=topic_id)
            return topic is not None
        except:
            return False

# Singleton instance
syllabus_client = SyllabusClient()
```

### Phase 3: Content Generation with Syllabus Data (Week 2)

```python
# app/api/v1/endpoints/generation.py

from fastapi import APIRouter, HTTPException, Depends
from app.services.syllabus_client import syllabus_client
from app.services.llm_service import llm_service
from app.schemas.generation import GenerationRequest, GenerationResponse

router = APIRouter()

@router.post("/generate", response_model=GenerationResponse)
async def generate_content(request: GenerationRequest):
    """
    Generate educational content for a topic
    
    Accepts either:
    - topic_id: Direct reference
    - grade + subject + chapter + topic: Hierarchical lookup
    """
    
    # Step 1: Get topic details from syllabus service
    try:
        topic_data = await syllabus_client.get_topic_details(
            topic_id=request.topic_id,
            grade=request.grade,
            subject=request.subject,
            chapter=request.chapter,
            topic=request.topic
        )
        
        if not topic_data:
            raise HTTPException(
                status_code=404,
                detail="Topic not found in syllabus"
            )
            
    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail=f"Failed to fetch topic from syllabus service: {str(e)}"
        )
    
    # Step 2: Generate content using LLM
    try:
        content = await llm_service.generate_content(
            topic_data=topic_data,
            content_type=request.content_type,
            difficulty_level=request.difficulty_level,
            custom_instructions=request.custom_instructions
        )
        
        return GenerationResponse(
            content_id=content.id,
            topic_id=topic_data["id"],
            content_type=request.content_type,
            content_blocks=content.content_blocks,
            quality_score=content.quality_score,
            generation_time_ms=content.generation_time_ms
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Content generation failed: {str(e)}"
        )
```

### Phase 4: Database Models (Week 2)

```python
# app/models/content_item.py

from sqlalchemy import Column, String, Integer, Boolean, DECIMAL, TIMESTAMP, Text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
import uuid

from app.database import Base

class ContentItem(Base):
    __tablename__ = "content_items"
    
    # Identity
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Relationship (stored, not enforced by FK since it's in different service)
    topic_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    
    # Content metadata
    content_type = Column(String(50), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text)
    
    # Content data (ContentRenderer format)
    content_blocks = Column(JSONB, nullable=False)
    
    # Generation metadata
    difficulty_level = Column(String(20))
    target_audience = Column(String(100))
    estimated_read_time = Column(Integer)
    
    # LLM metadata
    model_used = Column(String(50))
    prompt_version = Column(String(20))
    generation_tokens = Column(Integer)
    generation_cost = Column(DECIMAL(10, 6))
    
    # Quality metrics
    quality_score = Column(DECIMAL(3, 2))
    reviewed = Column(Boolean, default=False)
    reviewed_by = Column(String(100))
    reviewed_at = Column(TIMESTAMP(timezone=True))
    
    # Status
    status = Column(String(20), default='draft', index=True)
    
    # Soft delete
    is_active = Column(Boolean, default=True, index=True)
    deleted_at = Column(TIMESTAMP(timezone=True))
    
    # Audit
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), onupdate=func.now())
    created_by = Column(String(100))
    
    # Extensibility
    meta_data = Column(JSONB, default={})
```

---

## 🧪 Testing Strategy

### Unit Tests
```python
# tests/unit/test_syllabus_client.py

import pytest
from unittest.mock import AsyncMock, patch
from app.services.syllabus_client import SyllabusClient

@pytest.mark.asyncio
async def test_get_topic_by_id():
    client = SyllabusClient()
    
    mock_response = {
        "id": "topic-123",
        "name": "Linear Equations",
        "description": "...",
        "grade_name": "Grade 10"
    }
    
    with patch('httpx.AsyncClient.get') as mock_get:
        mock_get.return_value.json.return_value = mock_response
        mock_get.return_value.raise_for_status.return_value = None
        
        result = await client.get_topic_details(topic_id="topic-123")
        
        assert result["id"] == "topic-123"
        assert result["name"] == "Linear Equations"

@pytest.mark.asyncio
async def test_hierarchical_search():
    client = SyllabusClient()
    
    with patch('httpx.AsyncClient.get') as mock_get:
        mock_get.return_value.json.return_value = {
            "topics": [{"id": "topic-123", "name": "Linear Equations"}]
        }
        
        result = await client.get_topic_details(
            grade="Grade 10",
            subject="Mathematics",
            chapter="Algebra",
            topic="Linear Equations"
        )
        
        assert result is not None
```

### Integration Tests
```python
# tests/integration/test_content_generation.py

import pytest
from httpx import AsyncClient
from app.main import app

@pytest.mark.asyncio
async def test_generate_content_with_topic_id(test_client, mock_syllabus_api):
    """Test content generation using topic_id"""
    
    response = await test_client.post(
        "/api/v1/content/generate",
        json={
            "topic_id": "topic-123",
            "content_type": "short_notes",
            "difficulty_level": "intermediate"
        }
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["topic_id"] == "topic-123"
    assert data["content_type"] == "short_notes"
    assert "content_blocks" in data
    assert isinstance(data["content_blocks"], list)

@pytest.mark.asyncio
async def test_generate_content_with_hierarchy(test_client, mock_syllabus_api):
    """Test content generation using hierarchical search"""
    
    response = await test_client.post(
        "/api/v1/content/generate",
        json={
            "grade": "Grade 10",
            "subject": "Mathematics",
            "chapter": "Algebra",
            "topic": "Linear Equations",
            "content_type": "qa_pair"
        }
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["content_type"] == "qa_pair"
```

---

## 🔒 Error Handling & Resilience

### Circuit Breaker Pattern

```python
# app/utils/circuit_breaker.py

from datetime import datetime, timedelta
from typing import Callable
import asyncio

class CircuitBreaker:
    """
    Prevents cascading failures when syllabus service is down
    """
    def __init__(
        self, 
        failure_threshold: int = 5,
        timeout: int = 60,
        expected_exception: Exception = Exception
    ):
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.expected_exception = expected_exception
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "CLOSED"  # CLOSED, OPEN, HALF_OPEN
    
    async def call(self, func: Callable, *args, **kwargs):
        if self.state == "OPEN":
            if datetime.now() - self.last_failure_time > timedelta(seconds=self.timeout):
                self.state = "HALF_OPEN"
            else:
                raise Exception("Circuit breaker is OPEN - service unavailable")
        
        try:
            result = await func(*args, **kwargs)
            self._on_success()
            return result
        except self.expected_exception as e:
            self._on_failure()
            raise
    
    def _on_success(self):
        self.failure_count = 0
        self.state = "CLOSED"
    
    def _on_failure(self):
        self.failure_count += 1
        self.last_failure_time = datetime.now()
        if self.failure_count >= self.failure_threshold:
            self.state = "OPEN"

# Usage in syllabus client
syllabus_circuit_breaker = CircuitBreaker(failure_threshold=5, timeout=60)
```

### Retry with Exponential Backoff

```python
# app/utils/retry.py

import asyncio
from typing import Callable

async def retry_with_backoff(
    func: Callable,
    max_retries: int = 3,
    initial_delay: float = 1.0,
    backoff_factor: float = 2.0,
    *args,
    **kwargs
):
    """Retry function with exponential backoff"""
    delay = initial_delay
    
    for attempt in range(max_retries):
        try:
            return await func(*args, **kwargs)
        except Exception as e:
            if attempt == max_retries - 1:
                raise
            
            await asyncio.sleep(delay)
            delay *= backoff_factor
            logger.warning(f"Retry attempt {attempt + 1}/{max_retries} after {delay}s")
```

---

## 📈 Monitoring & Observability

### Health Check Endpoint

```python
# app/api/v1/endpoints/health.py

from fastapi import APIRouter, HTTPException
from app.services.syllabus_client import syllabus_client
from app.database import engine

router = APIRouter()

@router.get("/health")
async def health_check():
    """
    Check health of content service and its dependencies
    """
    status = {
        "service": "content-generator",
        "status": "healthy",
        "dependencies": {}
    }
    
    # Check database
    try:
        with engine.connect() as conn:
            conn.execute("SELECT 1")
        status["dependencies"]["database"] = "healthy"
    except Exception as e:
        status["dependencies"]["database"] = f"unhealthy: {str(e)}"
        status["status"] = "degraded"
    
    # Check syllabus API
    try:
        # Simple ping endpoint
        async with httpx.AsyncClient(timeout=5) as client:
            response = await client.get(f"{syllabus_client.base_url}/health")
            if response.status_code == 200:
                status["dependencies"]["syllabus_api"] = "healthy"
            else:
                status["dependencies"]["syllabus_api"] = f"unhealthy: {response.status_code}"
                status["status"] = "degraded"
    except Exception as e:
        status["dependencies"]["syllabus_api"] = f"unreachable: {str(e)}"
        status["status"] = "degraded"
    
    # Check Qdrant
    try:
        # Check Qdrant connection
        status["dependencies"]["qdrant"] = "healthy"
    except Exception as e:
        status["dependencies"]["qdrant"] = f"unhealthy: {str(e)}"
        status["status"] = "degraded"
    
    if status["status"] != "healthy":
        raise HTTPException(status_code=503, detail=status)
    
    return status
```

---

## 🚀 Deployment Considerations

### Environment Variables

```bash
# .env file for content service

# Service Configuration
SERVICE_NAME=content-generator
SERVICE_VERSION=1.0.0
PORT=8001

# Database
DATABASE_URL=postgresql://content_user:password@content-postgres:5432/content_db

# External Services
SYLLABUS_API_URL=http://syllabus-api:8000
SYLLABUS_API_TIMEOUT=10

# Qdrant
QDRANT_URL=http://qdrant:6333
QDRANT_COLLECTION_NAME=content_items

# OpenAI
OPENAI_API_KEY=sk-...
OPENAI_MODEL_SHORT_NOTES=gpt-4o-mini
OPENAI_MODEL_DETAILED=gpt-4o
OPENAI_MODEL_QA=gpt-4o-mini
OPENAI_MODEL_PROBLEM=gpt-4o
OPENAI_DEFAULT_MODEL=gpt-4o-mini

# Performance
MAX_CONCURRENT_GENERATIONS=5
GENERATION_TIMEOUT=60

# Monitoring
LOG_LEVEL=INFO
ENABLE_METRICS=true
```

### Docker Network Setup

```yaml
# docker-compose.yml for integrated deployment

version: '3.8'

networks:
  tulio-academy:
    driver: bridge

services:
  # Syllabus service
  syllabus-api:
    build: ./syllabus
    networks:
      - tulio-academy
    ports:
      - "8000:8000"
  
  # Content service
  content-api:
    build: ./content
    networks:
      - tulio-academy
    ports:
      - "8001:8001"
    environment:
      SYLLABUS_API_URL: http://syllabus-api:8000
    depends_on:
      - syllabus-api
      - content-postgres
      - qdrant
  
  content-postgres:
    image: postgres:15
    networks:
      - tulio-academy
    # ... config
  
  qdrant:
    image: qdrant/qdrant
    networks:
      - tulio-academy
    # ... config
```

---

## ✅ Benefits of This Approach

### 1. **Independence**
- Content service can be deployed, scaled, updated independently
- No tight coupling to syllabus codebase
- Different teams can own different services

### 2. **Resilience**
- Failure in one service doesn't crash the other
- Circuit breakers prevent cascading failures
- Graceful degradation possible

### 3. **Scalability**
- Scale content generation independently (compute-intensive)
- Scale syllabus lookup separately (read-heavy)
- Different caching strategies per service

### 4. **Technology Flexibility**
- Could rewrite syllabus in different language
- Could swap databases per service needs
- Can upgrade dependencies independently

### 5. **Clear Contracts**
- Well-defined API contracts between services
- Easy to mock for testing
- Clear ownership boundaries

### 6. **Development Velocity**
- Parallel development possible
- Easier to reason about smaller codebases
- Faster CI/CD pipelines per service

---

## 🎯 Next Steps

1. **Week 1-2**: Set up independent content service with database
2. **Week 2-3**: Implement syllabus client and API integration
3. **Week 3-4**: Build LLM generation pipeline
4. **Week 4-5**: Add validation, quality scoring, Qdrant integration
5. **Week 5-6**: Testing, monitoring, documentation
6. **Week 6+**: Production deployment and optimization

---

## 📚 Related Documentation

- **[context.md](./context.md)** - Original detailed technical plan
- **[DEVELOPMENT_PHILOSOPHY.md](./DEVELOPMENT_PHILOSOPHY.md)** - Design principles
- **[README.md](./README.md)** - Quick start guide
- **Syllabus API Documentation** - (Link to syllabus service docs)

---

*This modular architecture ensures that the content generator is a truly independent, scalable, and maintainable microservice that integrates seamlessly with the syllabus system while maintaining clear boundaries and responsibilities.*
