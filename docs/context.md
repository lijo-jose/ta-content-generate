# Educational Content Generation System - Project Context

## 📋 Overview

This document outlines the complete plan for building a modular content generation system that creates educational materials (short notes, Q&A, problems, detailed descriptions, quick references) for topics defined in the syllabus system. The generated content must be compatible with the ContentRenderer component format.

**Project Date:** October 28, 2025  
**Dependencies:** 
- Syllabus Management System (for topic metadata)
- ContentRenderer Component (for content display)

---

## 🎯 Core Objectives

### Primary Goals
1. **Generate Educational Content**: Create various content types for syllabus topics using LLM
2. **Format Compatibility**: All content must conform to ContentRenderer's format specification
3. **Independent Testing**: Self-contained system that can run and test independently
4. **Modular Design**: Plug-and-play architecture following syllabus philosophy
5. **Quality & Variation**: Support multiple content types with different styles and difficulty levels

### Content Types to Generate
1. **Short Notes** - Concise summaries (1-2 paragraphs)
2. **Detailed Description** - Comprehensive explanations with examples
3. **Quick Reference** - Key formulas, definitions, facts (card-based layout)
4. **Q&A** - Question and answer pairs (varying difficulty)
5. **Problems** - Practice problems with step-by-step solutions
6. **Flashcards** - Front/back style content for memorization

---

## 🏗️ Architecture

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Client Applications                       │
│                  (React with ContentRenderer)                    │
└───────────────────────────┬─────────────────────────────────────┘
                            │ HTTP/REST
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Content Generation API                        │
│                        (FastAPI Backend)                         │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  API Layer (Content CRUD + Generation Endpoints)         │  │
│  ├──────────────────────────────────────────────────────────┤  │
│  │  Service Layer                                            │  │
│  │  - LLM Content Generation Service (OpenAI)               │  │
│  │  - Content Validation Service                            │  │
│  │  - Syllabus Integration Service                          │  │
│  ├──────────────────────────────────────────────────────────┤  │
│  │  Data Layer (PostgreSQL + Qdrant)                        │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                            │
                ┌───────────┴───────────┐
                │                       │
                ▼                       ▼
┌──────────────────────────┐  ┌────────────────────────┐
│   PostgreSQL Database    │  │   Qdrant Vector DB     │
│  (Existing + Extended)   │  │   (New Collection)     │
│                          │  │                        │
│  Existing:               │  │  New Collection:       │
│  - grades                │  │  - content_items       │
│  - subjects              │  │    (vectors for        │
│  - chapters              │  │     semantic search)   │
│  - topics                │  │                        │
│                          │  │                        │
│  New Tables:             │  │  Payload includes:     │
│  - content_items         │  │  - content_item_id     │
│  - content_versions      │  │  - topic_id            │
│  - generation_requests   │  │  - content_type        │
│  - generation_metrics    │  │  - rendered_content    │
└──────────────────────────┘  │  - metadata            │
                              └────────────────────────┘
                                       │
                                       ▼
                              ┌─────────────────┐
                              │   OpenAI API    │
                              │  - GPT-4/4o     │
                              │  - Embeddings   │
                              └─────────────────┘
```

---

## 🗄️ Data Model

### PostgreSQL Schema Extensions

#### Table: content_items
Stores metadata and content blocks for generated educational content.

```sql
CREATE TABLE content_items (
    -- Identity
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Relationships
    topic_id UUID NOT NULL REFERENCES topics(id) ON DELETE CASCADE,
    
    -- Content metadata
    content_type VARCHAR(50) NOT NULL CHECK (
        content_type IN (
            'short_notes',
            'detailed_description', 
            'quick_reference',
            'qa_pair',
            'problem',
            'flashcard'
        )
    ),
    title VARCHAR(255) NOT NULL,
    description TEXT,
    
    -- Content data (ContentRenderer format)
    content_blocks JSONB NOT NULL, -- Array of content block objects
    
    -- Generation metadata
    difficulty_level VARCHAR(20) CHECK (
        difficulty_level IN ('beginner', 'intermediate', 'advanced')
    ),
    target_audience VARCHAR(100), -- e.g., "Grade 10 students"
    estimated_read_time INTEGER, -- in minutes
    
    -- LLM metadata
    model_used VARCHAR(50), -- e.g., "gpt-4o", "gpt-4"
    prompt_version VARCHAR(20), -- Track prompt iterations
    generation_tokens INTEGER,
    generation_cost DECIMAL(10, 6), -- Cost in USD
    
    -- Quality metrics
    quality_score DECIMAL(3, 2), -- 0.00 to 1.00
    reviewed BOOLEAN DEFAULT FALSE,
    reviewed_by VARCHAR(100),
    reviewed_at TIMESTAMP WITH TIME ZONE,
    
    -- Status
    status VARCHAR(20) DEFAULT 'draft' CHECK (
        status IN ('draft', 'published', 'archived', 'needs_review')
    ),
    
    -- Soft delete
    is_active BOOLEAN DEFAULT TRUE,
    deleted_at TIMESTAMP WITH TIME ZONE,
    
    -- Audit fields
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by VARCHAR(100),
    
    -- Metadata (extensibility)
    meta_data JSONB DEFAULT '{}'::jsonb,
    
    -- Indexes
    CONSTRAINT content_items_topic_type_unique UNIQUE (topic_id, content_type, is_active)
        WHERE is_active = TRUE
);

-- Indexes for performance
CREATE INDEX idx_content_items_topic_id ON content_items(topic_id) WHERE is_active = TRUE;
CREATE INDEX idx_content_items_type ON content_items(content_type) WHERE is_active = TRUE;
CREATE INDEX idx_content_items_status ON content_items(status) WHERE is_active = TRUE;
CREATE INDEX idx_content_items_created_at ON content_items(created_at);
CREATE INDEX idx_content_blocks ON content_items USING GIN (content_blocks);
```

#### Table: content_versions
Track content evolution and enable rollback.

```sql
CREATE TABLE content_versions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    content_item_id UUID NOT NULL REFERENCES content_items(id) ON DELETE CASCADE,
    version_number INTEGER NOT NULL,
    
    -- Snapshot of content at this version
    content_blocks JSONB NOT NULL,
    title VARCHAR(255),
    
    -- Version metadata
    change_description TEXT,
    model_used VARCHAR(50),
    generation_tokens INTEGER,
    
    -- Audit
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by VARCHAR(100),
    
    CONSTRAINT content_versions_item_version_unique UNIQUE (content_item_id, version_number)
);

CREATE INDEX idx_content_versions_item ON content_versions(content_item_id);
```

#### Table: generation_requests
Track LLM generation requests for analytics and debugging.

```sql
CREATE TABLE generation_requests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Request context
    topic_id UUID NOT NULL REFERENCES topics(id),
    content_type VARCHAR(50) NOT NULL,
    
    -- Request parameters
    prompt_template VARCHAR(100), -- Which template was used
    model VARCHAR(50),
    temperature DECIMAL(3, 2),
    max_tokens INTEGER,
    
    -- Request data
    full_prompt TEXT,
    system_message TEXT,
    
    -- Response data
    response_text TEXT,
    content_item_id UUID REFERENCES content_items(id),
    
    -- Metrics
    tokens_used INTEGER,
    cost DECIMAL(10, 6),
    latency_ms INTEGER, -- Response time
    
    -- Status
    status VARCHAR(20) DEFAULT 'pending' CHECK (
        status IN ('pending', 'success', 'failed', 'timeout')
    ),
    error_message TEXT,
    
    -- Timestamps
    requested_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    completed_at TIMESTAMP WITH TIME ZONE
);

CREATE INDEX idx_generation_requests_topic ON generation_requests(topic_id);
CREATE INDEX idx_generation_requests_status ON generation_requests(status);
CREATE INDEX idx_generation_requests_requested_at ON generation_requests(requested_at);
```

#### Table: generation_metrics
Aggregate metrics for monitoring and optimization.

```sql
CREATE TABLE generation_metrics (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    date DATE NOT NULL,
    content_type VARCHAR(50),
    model VARCHAR(50),
    
    -- Aggregate metrics
    total_requests INTEGER DEFAULT 0,
    successful_requests INTEGER DEFAULT 0,
    failed_requests INTEGER DEFAULT 0,
    
    total_tokens INTEGER DEFAULT 0,
    total_cost DECIMAL(10, 2) DEFAULT 0.00,
    
    avg_quality_score DECIMAL(3, 2),
    avg_latency_ms INTEGER,
    
    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    CONSTRAINT generation_metrics_date_type_model_unique 
        UNIQUE (date, content_type, model)
);

CREATE INDEX idx_generation_metrics_date ON generation_metrics(date);
```

---

### Qdrant Collection: content_items

**Collection Configuration:**
```python
collection_name = "content_items"
vector_size = 1536  # OpenAI text-embedding-3-small
distance = Distance.COSINE
```

**Point Structure:**
```python
{
    "id": "content_item_uuid",  # Same as PostgreSQL
    "vector": [...],  # Embedding of full rendered content
    "payload": {
        "content_item_id": "uuid",
        "topic_id": "uuid",
        "topic_name": "Linear Equations",
        "content_type": "short_notes",
        "title": "Quick Guide to Linear Equations",
        "difficulty_level": "beginner",
        
        # Hierarchical context
        "chapter_id": "uuid",
        "chapter_name": "Algebra Basics",
        "subject_id": "uuid",
        "subject_name": "Mathematics",
        "grade_id": "uuid",
        "grade_name": "Grade 10",
        
        # Content preview (for search results)
        "content_preview": "First 500 chars...",
        "estimated_read_time": 5,
        
        # Status
        "status": "published",
        "is_active": true,
        
        # Timestamps
        "created_at": "2025-10-28T10:00:00Z",
        "updated_at": "2025-10-28T10:00:00Z"
    }
}
```

**Why Separate Collection?**
- Different search use case (finding content vs finding topics)
- Different payload structure
- Independent scaling and optimization
- Easier to manage and monitor

---

## 🔄 Content Format Specification

### ContentRenderer Format
All generated content MUST be stored as a JSON array of content block objects following the ContentRenderer specification.

**Example Short Notes:**
```json
[
  {
    "type": "heading",
    "level": 2,
    "content": "Linear Equations - Quick Notes"
  },
  {
    "type": "paragraph",
    "content": "A linear equation is an equation where the highest power of the variable is 1."
  },
  {
    "type": "mixed",
    "content": "Standard form: $ax + b = 0$ where $a \\neq 0$"
  },
  {
    "type": "math",
    "content": "x = -\\frac{b}{a}",
    "display": "block"
  }
]
```

**Example Q&A:**
```json
[
  {
    "type": "heading",
    "level": 3,
    "content": "Question"
  },
  {
    "type": "mixed",
    "content": "Solve for $x$: $3x + 9 = 0$"
  },
  {
    "type": "heading",
    "level": 3,
    "content": "Solution"
  },
  {
    "type": "list",
    "items": [
      "Step 1: Subtract 9 from both sides: $3x = -9$",
      "Step 2: Divide by 3: $x = -3$"
    ],
    "ordered": true
  },
  {
    "type": "mixed",
    "content": "**Answer:** $x = -3$"
  }
]
```

**Example Quick Reference (Grid Layout):**
```json
[
  {
    "type": "heading",
    "level": 2,
    "content": "Algebra Formula Reference"
  },
  {
    "type": "grid",
    "columns": 3,
    "gap": "20px",
    "items": [
      {
        "type": "mixed",
        "content": "<div style=\"background: #e3f2fd; padding: 20px; border-radius: 8px;\"><h3>Linear</h3><p>$ax + b = 0$</p><p>$x = -\\frac{b}{a}$</p></div>"
      },
      {
        "type": "mixed",
        "content": "<div style=\"background: #f3e5f5; padding: 20px; border-radius: 8px;\"><h3>Quadratic</h3><p>$ax^2 + bx + c = 0$</p><p>$x = \\frac{-b \\pm \\sqrt{b^2-4ac}}{2a}$</p></div>"
      },
      {
        "type": "mixed",
        "content": "<div style=\"background: #e8f5e9; padding: 20px; border-radius: 8px;\"><h3>Powers</h3><p>$a^m \\cdot a^n = a^{m+n}$</p><p>$(a^m)^n = a^{mn}$</p></div>"
      }
    ]
  }
]
```

### Content Block Types Reference

For complete specification, see: `/content-vioew/LLM_CONTENT_GENERATION_GUIDE.md`

**Supported Types:**
- `heading` - Section titles (h1-h6)
- `paragraph` - Regular text paragraphs
- `text` - Plain text without formatting
- `math` - LaTeX mathematical equations (inline/block)
- `mixed` - Text with embedded math ($...$, $$...$$)
- `markdown` - Full markdown with optional math support
- `list` - Ordered/unordered lists
- `code` - Code blocks with syntax highlighting
- `html` - Sanitized HTML (for special formatting)
- `svg` - SVG graphics and diagrams
- `columns` - Simple multi-column layouts
- `grid` - Advanced grid layouts with spanning

---

## 🛠️ Technology Stack

### Backend
- **Python 3.13** - Latest stable version
- **FastAPI** - Web framework for APIs
- **SQLAlchemy 2.0** - ORM with async support
- **Pydantic v2** - Data validation and serialization
- **Alembic** - Database migrations
- **PostgreSQL 17** - Relational database (extends syllabus DB)
- **Qdrant** - Vector database (new collection)
- **OpenAI API** - LLM for content generation + embeddings

### Dependencies
- `openai` - Official OpenAI Python client
- `qdrant-client` - Qdrant Python SDK
- `asyncpg` - Async PostgreSQL driver
- `jinja2` - Prompt templating
- `jsonschema` - Content validation
- `pydantic` - Schema validation

---

## ⚙️ Configuration & Environment Variables

### Required Environment Variables

```bash
# Database
DATABASE_URL=postgresql://user:password@host:5432/database

# Qdrant
QDRANT_URL=http://localhost:6333
QDRANT_HOST=localhost
QDRANT_PORT=6333

# OpenAI API
OPENAI_API_KEY=sk-...

# LLM Model Configuration (per content type)
OPENAI_MODEL_SHORT_NOTES=gpt-4o-mini      # For short notes
OPENAI_MODEL_DETAILED=gpt-4o              # For detailed descriptions
OPENAI_MODEL_QUICK_REF=gpt-4o-mini        # For quick references
OPENAI_MODEL_QA=gpt-4o-mini               # For Q&A pairs
OPENAI_MODEL_PROBLEM=gpt-4o               # For complex problems
OPENAI_MODEL_FLASHCARD=gpt-4o-mini        # For flashcards

# Or use a single model for all content types
OPENAI_DEFAULT_MODEL=gpt-4o-mini

# Embedding Model
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
EMBEDDING_DIMENSIONS=1536

# Syllabus Integration
SYLLABUS_API_URL=http://localhost:8000

# Application Settings
ENVIRONMENT=development
LOG_LEVEL=INFO
```

### Model Selection Strategy

**Configurable per Content Type:**
The system supports different models for different content types based on complexity:

1. **Simple Content** (short notes, quick ref, flashcards, Q&A):
   - Default: `gpt-4o-mini`
   - Cost: ~$0.15/1M input tokens, ~$0.60/1M output tokens
   - Use case: Concise, straightforward content

2. **Complex Content** (detailed descriptions, problems):
   - Default: `gpt-4o`
   - Cost: ~$2.50/1M input tokens, ~$10.00/1M output tokens
   - Use case: Comprehensive explanations, step-by-step solutions

**Configuration Priority:**
```python
# In config.py
class Settings(BaseSettings):
    # Try content-type specific model first
    def get_model_for_content_type(self, content_type: str) -> str:
        model_map = {
            "short_notes": self.OPENAI_MODEL_SHORT_NOTES,
            "detailed_description": self.OPENAI_MODEL_DETAILED,
            "quick_reference": self.OPENAI_MODEL_QUICK_REF,
            "qa_pair": self.OPENAI_MODEL_QA,
            "problem": self.OPENAI_MODEL_PROBLEM,
            "flashcard": self.OPENAI_MODEL_FLASHCARD,
        }
        # Fall back to default model if specific one not set
        return model_map.get(content_type) or self.OPENAI_DEFAULT_MODEL
```

**Benefits of Configurable Models:**
- ✅ **Flexibility**: Switch models without code changes
- ✅ **Cost Optimization**: Use cheaper models where appropriate
- ✅ **Testing**: Test with different models easily
- ✅ **Future-Proofing**: Easy to adopt new models (gpt-5, etc.)
- ✅ **Environment-Specific**: Use different models in dev vs prod

---

## 📂 Project Structure

```
content/
├── context.md                     # This file
├── DEVELOPMENT_PHILOSOPHY.md      # Philosophical approach
├── README.md                      # Setup and usage guide
├── docker-compose.yml             # Extend syllabus services
├── .env.example                   # Environment variables
│
├── schema/                        # Database schema
│   ├── 01_content_tables.sql     # PostgreSQL content tables
│   ├── 02_seed_content.sql       # Sample content data
│   └── init.sh                   # Schema initialization
│
├── server/                        # FastAPI backend
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py               # FastAPI app (content module)
│   │   │
│   │   ├── api/                  # API endpoints
│   │   │   ├── __init__.py
│   │   │   ├── content_items.py  # CRUD for content items
│   │   │   ├── generation.py    # Content generation endpoints
│   │   │   ├── search.py        # Content search
│   │   │   └── health.py        # Health checks
│   │   │
│   │   ├── core/                 # Configuration
│   │   │   ├── __init__.py
│   │   │   ├── config.py        # Settings
│   │   │   ├── database.py      # DB connections
│   │   │   └── qdrant_client.py # Qdrant setup
│   │   │
│   │   ├── models/               # SQLAlchemy models
│   │   │   ├── __init__.py
│   │   │   ├── content_item.py
│   │   │   ├── content_version.py
│   │   │   ├── generation_request.py
│   │   │   └── generation_metrics.py
│   │   │
│   │   ├── schemas/              # Pydantic schemas
│   │   │   ├── __init__.py
│   │   │   ├── content_item.py   # Content CRUD schemas
│   │   │   ├── generation.py    # Generation request/response
│   │   │   ├── content_block.py # ContentRenderer block validation
│   │   │   └── search.py        # Search schemas
│   │   │
│   │   ├── services/             # Business logic
│   │   │   ├── __init__.py
│   │   │   ├── content_crud.py  # Content CRUD operations
│   │   │   ├── llm_generation.py # LLM content generation
│   │   │   ├── content_validator.py # Validate format
│   │   │   ├── syllabus_integration.py # Fetch topic data
│   │   │   ├── qdrant_service.py # Vector operations
│   │   │   ├── embedding_service.py # Generate embeddings
│   │   │   └── metrics_service.py # Track metrics
│   │   │
│   │   ├── prompts/              # LLM prompt templates
│   │   │   ├── __init__.py
│   │   │   ├── short_notes.py
│   │   │   ├── detailed_description.py
│   │   │   ├── quick_reference.py
│   │   │   ├── qa_pair.py
│   │   │   ├── problem.py
│   │   │   └── flashcard.py
│   │   │
│   │   └── utils/                # Utilities
│   │       ├── __init__.py
│   │       ├── content_renderer_validator.py
│   │       ├── cost_calculator.py
│   │       └── text_utils.py
│   │
│   ├── tests/                    # Tests
│   │   ├── unit/
│   │   ├── integration/
│   │   └── fixtures/
│   │
│   ├── alembic/                  # Migrations
│   │   ├── versions/
│   │   └── env.py
│   │
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── alembic.ini
│   └── README.md
│
└── docs/                         # Documentation
    ├── API.md                    # API documentation
    ├── CONTENT_TYPES.md          # Content type specifications
    ├── PROMPT_GUIDE.md           # Prompt engineering guide
    └── INTEGRATION.md            # Integration with syllabus
```

---

## 🔌 Integration with Syllabus System

### Database Integration Strategy

**Option 1: Extend Syllabus Database (RECOMMENDED)**
- Add content tables to existing PostgreSQL database
- Share database instance, separate schemas if needed
- Leverage existing topics, chapters, subjects, grades
- Simpler deployment and management

**Option 2: Separate Database**
- Independent PostgreSQL instance
- Requires API calls to syllabus for topic metadata
- Better isolation but more complex

**Decision: Option 1** - Extend existing database
- Follows philosophy of simplicity
- Easier to maintain referential integrity
- Shared Docker volume

### Qdrant Integration Strategy

**Decision: Separate Collection**
- Create new collection: `content_items`
- Separate from syllabus's `syllabus_topics` collection
- Different search use case and payload structure
- Same Qdrant instance (shared service)

### Docker Compose Extension

**Strategy: Extend syllabus docker-compose.yml**

```yaml
# In content/docker-compose.yml
version: '3.9'

services:
  # Reuse syllabus services
  postgres:
    extends:
      file: ../syllabus/docker-compose.yml
      service: postgres
    volumes:
      - ../syllabus/data/postgres:/var/lib/postgresql/data
      - ./schema:/docker-entrypoint-initdb.d/content:ro
  
  qdrant:
    extends:
      file: ../syllabus/docker-compose.yml
      service: qdrant
    volumes:
      - ../syllabus/data/qdrant:/qdrant/storage
  
  # Content generation service
  content-backend:
    build:
      context: ./server
      dockerfile: Dockerfile
    container_name: content_backend
    ports:
      - "8001:8001"  # Different port from syllabus
    environment:
      DATABASE_URL: postgresql://syllabus:password@postgres:5432/syllabus
      QDRANT_URL: http://qdrant:6333
      OPENAI_API_KEY: ${OPENAI_API_KEY}
      SYLLABUS_API_URL: http://backend:8000  # Call syllabus API
      # LLM Model Configuration
      OPENAI_MODEL_SHORT_NOTES: ${OPENAI_MODEL_SHORT_NOTES:-gpt-4o-mini}
      OPENAI_MODEL_DETAILED: ${OPENAI_MODEL_DETAILED:-gpt-4o}
      OPENAI_MODEL_QUICK_REF: ${OPENAI_MODEL_QUICK_REF:-gpt-4o-mini}
      OPENAI_MODEL_QA: ${OPENAI_MODEL_QA:-gpt-4o-mini}
      OPENAI_MODEL_PROBLEM: ${OPENAI_MODEL_PROBLEM:-gpt-4o}
      OPENAI_MODEL_FLASHCARD: ${OPENAI_MODEL_FLASHCARD:-gpt-4o-mini}
      # Or use a single model for all
      OPENAI_DEFAULT_MODEL: ${OPENAI_DEFAULT_MODEL:-gpt-4o-mini}
    volumes:
      - ./server:/app
    depends_on:
      - postgres
      - qdrant
    networks:
      - syllabus_network

networks:
  syllabus_network:
    external: true
```

**Alternative: Unified docker-compose.yml**
- Merge content services into syllabus docker-compose
- Single command to start everything
- Better for integrated development

---

## 🎨 Content Generation Workflow

### 1. Generate Content for Topic

```
User Request → API Endpoint
              ↓
         Fetch Topic Data (from syllabus DB)
              ↓
         Select Prompt Template
              ↓
         Determine Model (from config based on content_type)
              ↓
         Render Prompt with Topic Context
              ↓
         Call OpenAI API (model from env config)
              ↓
         Parse Response → Validate Format
              ↓
         Generate Embedding
              ↓
         Store in PostgreSQL (content_blocks)
              ↓
         Store in Qdrant (vector + payload)
              ↓
         Log Generation Request (model used, cost)
              ↓
         Return Content to User
```

### 2. Content Generation API Flow

**Endpoint:** `POST /api/v1/content/generate`

**Request:**
```json
{
  "topic_id": "uuid",
  "content_type": "short_notes",
  "difficulty_level": "intermediate",
  "options": {
    "include_examples": true,
    "include_diagrams": false,
    "style": "conversational",
    "target_length": "medium"
  }
}
```

**Process:**
1. Validate topic exists (call syllabus API)
2. Check if content already exists (based on type + topic)
3. Fetch topic metadata and existing content from syllabus
4. Determine model to use (from config based on content_type)
5. Load appropriate prompt template
6. Render prompt with context
7. Call OpenAI API with selected model
8. Parse and validate response against ContentRenderer schema
9. Save to database and Qdrant
10. Return generated content

**Response:**
```json
{
  "content_item_id": "uuid",
  "topic_id": "uuid",
  "content_type": "short_notes",
  "title": "Linear Equations - Quick Guide",
  "content_blocks": [...],  // ContentRenderer format
  "metadata": {
    "model_used": "gpt-4o-mini",  // Actual model from config
    "tokens_used": 1500,
    "generation_cost": 0.0045,
    "estimated_read_time": 5
  },
  "created_at": "2025-10-28T10:00:00Z"
}
```

### 3. Batch Generation

**Endpoint:** `POST /api/v1/content/batch-generate`

Generate content for multiple topics at once.

```json
{
  "topic_ids": ["uuid1", "uuid2", "uuid3"],
  "content_types": ["short_notes", "quick_reference"],
  "difficulty_level": "intermediate"
}
```

Returns job ID for tracking progress.

---

## 🤖 LLM Prompt Engineering

### Prompt Template Structure

Each content type has a dedicated prompt template with:

1. **System Message** - Define role and constraints
2. **Context Injection** - Topic metadata, hierarchy
3. **Format Specification** - ContentRenderer format examples
4. **Content Guidelines** - Style, length, complexity
5. **Output Format** - JSON array structure

### Example: Short Notes Prompt

**System Message:**
```
You are an expert educational content creator specializing in clear, 
concise explanations. Generate short study notes in the ContentRenderer 
format - a JavaScript array of content block objects.
```

**User Message Template:**
```jinja2
Generate short study notes for the following topic:

TOPIC HIERARCHY:
- Grade: {{ grade_name }}
- Subject: {{ subject_name }}
- Chapter: {{ chapter_name }}
- Topic: {{ topic_name }}

TOPIC DESCRIPTION:
{{ topic_description }}

EXISTING CONTENT (for reference):
{{ topic_content_preview }}

REQUIREMENTS:
- Target Audience: {{ target_audience }}
- Difficulty Level: {{ difficulty_level }}
- Length: 2-3 paragraphs
- Include: Key concepts, 1-2 formulas, 1 example
- Style: Clear, student-friendly

OUTPUT FORMAT:
Return ONLY a valid JavaScript array of content blocks. Use these types:
- heading: For titles
- mixed: For text with inline math using $...$
- math: For block equations using LaTeX
- list: For key points

EXAMPLE OUTPUT:
[
  { "type": "heading", "level": 2, "content": "Topic Title" },
  { "type": "mixed", "content": "Explanation with $math$..." },
  { "type": "math", "content": "x = \\frac{a}{b}", "display": "block" }
]

Generate the content now:
```

### Prompt Validation

Before sending to LLM:
- Validate all variables are populated
- Check token count (stay within limits)
- Log prompt for debugging

After receiving response:
- Validate JSON structure
- Validate against ContentRenderer schema
- Check for malformed LaTeX
- Verify all required fields present

---

## 📊 Quality Assurance & Validation

### Content Validation Pipeline

```
LLM Response
    ↓
1. JSON Structure Validation
    ↓
2. ContentRenderer Schema Validation
    ↓
3. LaTeX Syntax Validation
    ↓
4. HTML Sanitization (if html blocks present)
    ↓
5. Length and Complexity Checks
    ↓
6. Educational Quality Metrics
    ↓
7. Store with Quality Score
```

### Quality Metrics

**Automated Metrics:**
- Format compliance (0-1 score)
- LaTeX validity (0-1 score)
- Length appropriateness (0-1 score)
- Complexity match (0-1 score)
- Overall quality score: weighted average

**Manual Review:**
- Educational accuracy
- Pedagogical effectiveness
- Engagement level
- Mark as reviewed in database

### Validation Service

```python
class ContentValidator:
    def validate_content_blocks(self, blocks: List[Dict]) -> ValidationResult:
        """Validate content blocks against ContentRenderer schema."""
        
    def validate_math(self, latex: str) -> bool:
        """Check LaTeX syntax validity."""
        
    def calculate_quality_score(self, content_item: ContentItem) -> float:
        """Calculate automated quality score."""
        
    def check_educational_standards(self, content: Dict) -> List[str]:
        """Check against educational guidelines."""
```

---

## 🔍 Search & Discovery

### Search Capabilities

1. **Semantic Search** - Find content by meaning
2. **Filter by Type** - Short notes, Q&A, problems, etc.
3. **Filter by Topic** - Within specific topics
4. **Filter by Difficulty** - Beginner, intermediate, advanced
5. **Filter by Grade/Subject** - Hierarchical filtering

### Search Endpoint

**Endpoint:** `POST /api/v1/content/search`

**Request:**
```json
{
  "query": "explain quadratic formula",
  "content_types": ["short_notes", "detailed_description"],
  "difficulty_level": "intermediate",
  "filters": {
    "grade_id": "uuid",
    "subject_id": "uuid"
  },
  "limit": 10,
  "offset": 0
}
```

**Response:**
```json
{
  "results": [
    {
      "content_item_id": "uuid",
      "title": "Quadratic Formula Explained",
      "content_type": "detailed_description",
      "score": 0.95,
      "preview": "The quadratic formula is...",
      "metadata": {...}
    }
  ],
  "total": 45,
  "has_more": true
}
```

---

## 📈 Monitoring & Analytics

### Metrics to Track

**Generation Metrics:**
- Total content generated (by type, by date)
- Token usage and costs
- Average generation time
- Success/failure rates
- Model performance comparison

**Quality Metrics:**
- Average quality scores
- Review rates
- Content revisions

**Usage Metrics:**
- Content views/access
- Search queries
- Popular content types

### Monitoring Dashboard Endpoints

```
GET /api/v1/metrics/generation-summary
GET /api/v1/metrics/costs
GET /api/v1/metrics/quality-trends
GET /api/v1/metrics/usage-stats
```

---

## 🔐 Security & Best Practices

Following syllabus development philosophy:

### 1. Input Validation
- Pydantic schemas for all inputs
- Sanitize HTML content
- Validate LaTeX to prevent injection

### 2. Rate Limiting
- Limit generation requests per user/IP
- Prevent OpenAI API abuse
- Queue system for batch requests

### 3. Cost Management
- Track OpenAI API costs
- Set daily/monthly spending limits
- Alert on cost thresholds

### 4. Error Handling
- Graceful degradation
- Structured error responses
- Comprehensive logging

### 5. Data Privacy
- No authentication in module (handled by parent app)
- No PII in logs
- Secure API key management

---

## 🚀 Development Roadmap

### Phase 1: Foundation (Week 1-2)
- [ ] Set up project structure
- [ ] Create database schema and migrations
- [ ] Set up Docker Compose integration
- [ ] Implement basic CRUD for content_items
- [ ] Create Qdrant collection and basic operations

### Phase 2: LLM Integration (Week 2-3)
- [ ] Implement prompt templates
- [ ] Build LLM generation service
- [ ] Create content validation pipeline
- [ ] Implement content generation API
- [ ] Test with each content type

### Phase 3: Quality & Search (Week 3-4)
- [ ] Implement quality scoring
- [ ] Build search functionality
- [ ] Add filtering and pagination
- [ ] Create review workflow

### Phase 4: Optimization & Analytics (Week 4-5)
- [ ] Implement metrics tracking
- [ ] Add cost monitoring
- [ ] Optimize prompts for token usage
- [ ] Create analytics endpoints
- [ ] Performance tuning

### Phase 5: Testing & Documentation (Week 5-6)
- [ ] Write unit tests
- [ ] Write integration tests
- [ ] API documentation
- [ ] User guides
- [ ] Integration guide for main app

---

## 🧪 Testing Strategy

### Independent Testing

**Goal:** Test content generation without full syllabus system

**Approach:**
1. Seed test topics in database
2. Mock syllabus API responses
3. Test generation pipeline end-to-end
4. Validate output format
5. Test search and retrieval

### Test Data

Create sample topics across:
- Multiple subjects (Math, Physics, Chemistry)
- Various grades (9, 10, 11, 12)
- Different complexity levels
- Diverse content types (formulas, problems, concepts)

### Test Coverage

- **Unit Tests**: Services, validators, utilities
- **Integration Tests**: API endpoints, database, Qdrant
- **Format Tests**: ContentRenderer compatibility
- **Quality Tests**: Generated content quality
- **Performance Tests**: Generation speed, costs

---

## 💡 Key Design Decisions

Following the syllabus development philosophy:

### 1. **Why Extend Syllabus Database?**
- **Question:** Separate database or shared?
- **Constraint:** Content is tightly coupled to topics
- **Decision:** Extend existing database
- **Why:** Simpler, maintains referential integrity, follows "subtract before adding"

### 2. **Why Separate Qdrant Collection?**
- **Question:** Same collection or separate?
- **Constraint:** Different search patterns and payloads
- **Decision:** Separate `content_items` collection
- **Why:** Different use case, easier to optimize, cleaner separation of concerns

### 3. **Why Store ContentRenderer Format?**
- **Question:** Store as markdown or structured blocks?
- **Constraint:** Must work with ContentRenderer
- **Decision:** Store as JSON array of content blocks
- **Why:** No transformation needed, validates format early, easier debugging

### 4. **Why Track Every Generation Request?**
- **Question:** Log all LLM calls or just results?
- **Constraint:** OpenAI costs money, need accountability
- **Decision:** Log every request with full context
- **Why:** Cost tracking, debugging, prompt optimization, analytics

### 5. **Why Version Content?**
- **Question:** Overwrite or keep history?
- **Constraint:** Generated content may need iteration
- **Decision:** Version table with rollback capability
- **Why:** Learn from iterations, A/B testing, safety net

### 6. **Why Quality Scoring?**
- **Question:** Accept all generated content?
- **Constraint:** LLMs can produce variable quality
- **Decision:** Automated quality metrics + manual review
- **Why:** Filter poor content, improve prompts, measure effectiveness

---

## 🎓 Educational Content Guidelines

### Content Type Specifications

#### 1. Short Notes
- **Length:** 150-300 words
- **Structure:** 2-3 paragraphs
- **Include:** Key concept, formula, simple example
- **Style:** Concise, clear, student-friendly
- **Format:** heading, mixed, math, list

#### 2. Detailed Description
- **Length:** 500-1000 words
- **Structure:** Introduction, explanation, examples, summary
- **Include:** Concepts, formulas, 2-3 examples, diagrams
- **Style:** Comprehensive, pedagogical
- **Format:** heading, mixed, math, grid (for examples)

#### 3. Quick Reference
- **Length:** Minimal text, formula-focused
- **Structure:** Card-based grid layout
- **Include:** Formulas, definitions, key facts
- **Style:** Visual, scannable
- **Format:** grid with styled cards

#### 4. Q&A Pairs
- **Length:** 100-200 words per Q&A
- **Structure:** Question → Solution steps → Answer
- **Include:** Problem, step-by-step solution
- **Style:** Instructional, clear reasoning
- **Format:** heading, mixed, list (for steps), math

#### 5. Problems
- **Length:** 200-400 words
- **Structure:** Problem statement → Approach → Solution → Verification
- **Include:** Scenario, solution path, final answer
- **Style:** Structured, educational
- **Format:** mixed, list, math

#### 6. Flashcards
- **Length:** 50-100 words total
- **Structure:** Front (question/term) → Back (answer/definition)
- **Include:** Concise Q&A or term/definition
- **Style:** Memorization-focused
- **Format:** grid with front/back cards

---

## 🔗 API Design

### RESTful Endpoints

#### Content Items

```
GET    /api/v1/content                    # List all content
GET    /api/v1/content/{id}              # Get specific content
POST   /api/v1/content                    # Create content (manual)
PUT    /api/v1/content/{id}              # Update content
DELETE /api/v1/content/{id}              # Delete content (soft)
```

#### Generation

```
POST   /api/v1/content/generate          # Generate single content
POST   /api/v1/content/batch-generate    # Batch generation
GET    /api/v1/content/generation/{job_id} # Check batch status
POST   /api/v1/content/regenerate/{id}   # Regenerate existing
```

#### Topic Content

```
GET    /api/v1/topics/{topic_id}/content # Get all content for topic
POST   /api/v1/topics/{topic_id}/generate # Generate for topic
```

#### Search

```
POST   /api/v1/content/search            # Semantic search
GET    /api/v1/content/search/filters    # Available filters
```

#### Quality & Review

```
POST   /api/v1/content/{id}/review       # Mark as reviewed
PUT    /api/v1/content/{id}/score        # Update quality score
GET    /api/v1/content/pending-review    # List pending items
```

#### Metrics

```
GET    /api/v1/metrics/generation        # Generation statistics
GET    /api/v1/metrics/costs             # Cost breakdown
GET    /api/v1/metrics/quality           # Quality trends
```

#### Health

```
GET    /api/v1/health                    # Basic health check
GET    /api/v1/health/detailed           # Detailed status
```

---

## 🌐 Frontend Integration

### ContentRenderer Integration

**Fetch and Display Content:**

```javascript
import ContentRenderer from './ContentRenderer';

// Fetch content from API
const response = await fetch(`/api/v1/content/${contentId}`);
const data = await response.json();

// Render with ContentRenderer
<ContentRenderer content={data.content_blocks} />
```

### Content Preview Component

```javascript
function ContentPreview({ topicId, contentType }) {
  const [content, setContent] = useState(null);
  
  useEffect(() => {
    fetch(`/api/v1/topics/${topicId}/content?type=${contentType}`)
      .then(res => res.json())
      .then(data => setContent(data.content_blocks));
  }, [topicId, contentType]);
  
  if (!content) return <div>Loading...</div>;
  
  return <ContentRenderer content={content} />;
}
```

---

## 🎯 Success Criteria

### Technical Success
- [ ] All content types can be generated
- [ ] 100% ContentRenderer format compliance
- [ ] Search returns relevant results
- [ ] Generation time < 10 seconds per item
- [ ] Quality score > 0.8 for 90% of content
- [ ] Zero format validation errors

### Business Success
- [ ] Cost per content item < $0.05
- [ ] 95% generation success rate
- [ ] Content covers 80% of syllabus topics
- [ ] Positive quality reviews (manual)

### Integration Success
- [ ] Seamlessly integrates with syllabus
- [ ] ContentRenderer displays all content correctly
- [ ] Can run independently for testing
- [ ] Easy to deploy with Docker

---

## 📚 Resources & References

### Internal Documentation
- `/syllabus/DEVELOPMENT_PHILOSOPHY.md` - Development approach
- `/syllabus/context.md` - Syllabus system architecture
- `/content-vioew/LLM_CONTENT_GENERATION_GUIDE.md` - Content format spec
- `/content-vioew/GRID_LAYOUT_GUIDE.md` - Grid layout documentation

### External Resources
- OpenAI API Documentation
- Qdrant Documentation
- FastAPI Documentation
- SQLAlchemy Documentation
- ContentRenderer Component (in content-vioew)

---

## 🤔 Open Questions & Future Considerations

### Questions to Resolve
1. Should content be regenerated periodically (curriculum updates)?
2. How to handle multiple languages?
3. Should we support content suggestions/edits from users?
4. How to handle diagram generation (beyond SVG)?
5. Integration with assessment/quiz systems?

### Future Enhancements
- AI-powered content improvement suggestions
- Automatic difficulty level adjustment
- Personalized content based on student performance
- Multi-modal content (audio, video integration)
- Collaborative content editing
- Content recommendation engine

---

## 📝 Development Philosophy Alignment

This project follows the same principles established in the syllabus system:

### 1. Clear Intent
**Goal:** Generate educational content that works perfectly with ContentRenderer

### 2. Question Everything
- Why this content type? (Student needs)
- Why this format? (ContentRenderer compatibility)
- Why this database structure? (Query patterns)
- Why track everything? (Cost and quality management)

### 3. Embrace Constraints
- **Constraint:** Must match ContentRenderer format
- **Result:** Clear validation pipeline, early error detection
- **Constraint:** OpenAI costs money
- **Result:** Comprehensive cost tracking, optimization focus

### 4. Iterate Rapidly
- Build one content type at a time
- Test with real topics
- Refine prompts based on output
- Improve validation iteratively

### 5. Simplicity Through Subtraction
- No custom content formats (use ContentRenderer spec)
- No complex state management (CRUD + generation)
- No over-engineering (start simple, add as needed)

### 6. Learn from Failure
- Log every generation attempt
- Track what works and what doesn't
- Iterate on prompts based on failures
- Build validation from common errors

---

## 🎬 Getting Started

### Prerequisites
- Docker and Docker Compose
- OpenAI API key
- Syllabus system running (or can start together)

### Quick Start

```bash
# 1. Clone and navigate
cd /Users/lijojose/work/tulio-academy/content

# 2. Copy environment template
cp .env.example .env

# 3. Add your OpenAI API key to .env
OPENAI_API_KEY=your-key-here

# 4. Start services (with syllabus)
docker-compose up -d

# 5. Run migrations
docker-compose exec content-backend alembic upgrade head

# 6. Test generation
curl -X POST http://localhost:8001/api/v1/content/generate \
  -H "Content-Type: application/json" \
  -d '{
    "topic_id": "some-topic-uuid",
    "content_type": "short_notes",
    "difficulty_level": "intermediate"
  }'
```

### Next Steps
1. Review generated content
2. Test with ContentRenderer
3. Adjust prompts as needed
4. Generate content for more topics
5. Monitor quality and costs

---

**Document Version:** 1.0  
**Last Updated:** October 28, 2025  
**Status:** Planning Phase  

**Next Action:** Review this plan and begin Phase 1 implementation.
