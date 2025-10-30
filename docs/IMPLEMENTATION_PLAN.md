# Content Generator - Implementation Plan & Frontend Specification

**Date:** October 30, 2025  
**Purpose:** Complete implementation plan for Content Generator (generation + viewing only)  
**Scope:** Internal tool for content creation and management, NOT end-user learning application

---

## 🎯 Project Scope

### What This Application Does
- **Generate** educational content using LLM (questions, notes, explanations)
- **Review & Edit** generated content
- **Manage** content library (search, filter, organize)
- **Preview** content rendering
- **Track** generation metrics and costs
- **Publish** content to be consumed by learning applications

### What This Application Does NOT Do
- ❌ Student learning interface
- ❌ Taking exams/quizzes
- ❌ Student progress tracking
- ❌ Grading student responses

> **Note:** The learning/assessment application will be separate and will consume content via API.

---

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        CONTENT GENERATOR SYSTEM                              │
│                    (Internal Tool for Content Creation)                      │
└─────────────────────────────────────────────────────────────────────────────┘

┌──────────────────────────┐         ┌──────────────────────────────────────┐
│   FRONTEND (React)       │         │   BACKEND (FastAPI)                   │
│   Port: 3001             │ ◄────── │   Port: 8001                          │
│                          │         │                                       │
│  Pages:                  │         │  Services:                            │
│  • Dashboard             │         │  • Content Generation Service         │
│  • Content Library       │         │  • Syllabus Client                    │
│  • Generate Content      │         │  • LLM Service (OpenAI)               │
│  • Content Editor        │         │  • Validation Service                 │
│  • Content Preview       │         │  • Qdrant Service                     │
│  • Batch Generator       │         │  • Metrics Service                    │
│  • Analytics Dashboard   │         │                                       │
│  • Question Bank         │         │  API Endpoints:                       │
│  • Exam Builder          │         │  • /api/v1/content/*                  │
│  • Settings              │         │  • /api/v1/generation/*               │
└──────────────────────────┘         │  • /api/v1/composite/*                │
                                     │  • /api/v1/analytics/*                │
                                     └──────────────┬───────────────────────┘
                                                    │
                                     ┌──────────────┴───────────────┐
                                     │                              │
                          ┌──────────▼─────────┐      ┌────────────▼────────┐
                          │  Content Database  │      │  Qdrant Vector DB   │
                          │  (PostgreSQL)      │      │  (Semantic Search)  │
                          │  Port: 5433        │      │  Port: 6333         │
                          └────────────────────┘      └─────────────────────┘
                                     │
                          ┌──────────▼────────────┐
                          │  Syllabus Service     │
                          │  (Microservice)       │
                          │  Port: 8000           │
                          │  GET /topics/{id}     │
                          │  GET /topics/search   │
                          └───────────────────────┘
                                     │
                          ┌──────────▼────────────┐
                          │  Syllabus Database    │
                          │  (PostgreSQL)         │
                          │  Port: 5432           │
                          └───────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│                    LEARNING APPLICATION (Future/Separate)                    │
│                                                                              │
│  • Consumes content via API from Content Generator                          │
│  • Student interface for viewing content                                    │
│  • Taking assessments                                                       │
│  • Progress tracking                                                        │
│  • Grading                                                                  │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 📦 Docker Compose Architecture

### Integrated Docker Compose Setup

```yaml
# docker-compose.yml
# Runs BOTH Syllabus and Content Generator systems

version: '3.8'

networks:
  tulio-academy:
    driver: bridge

services:
  # ============================================================================
  # SYLLABUS MICROSERVICE (Existing)
  # ============================================================================
  
  syllabus-postgres:
    image: postgres:15
    container_name: syllabus-postgres
    environment:
      POSTGRES_DB: syllabus_db
      POSTGRES_USER: syllabus_user
      POSTGRES_PASSWORD: ${SYLLABUS_DB_PASSWORD:-syllabus_pass}
    volumes:
      - syllabus_postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"
    networks:
      - tulio-academy
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U syllabus_user -d syllabus_db"]
      interval: 10s
      timeout: 5s
      retries: 5

  syllabus-api:
    build: ../syllabus
    container_name: syllabus-api
    environment:
      DATABASE_URL: postgresql://syllabus_user:${SYLLABUS_DB_PASSWORD:-syllabus_pass}@syllabus-postgres:5432/syllabus_db
      QDRANT_URL: http://qdrant:6333
      QDRANT_COLLECTION: syllabus_topics
    ports:
      - "8000:8000"
    networks:
      - tulio-academy
    depends_on:
      syllabus-postgres:
        condition: service_healthy
    volumes:
      - ../syllabus/app:/app/app
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

  # ============================================================================
  # CONTENT GENERATOR MICROSERVICE (New)
  # ============================================================================
  
  content-postgres:
    image: postgres:15
    container_name: content-postgres
    environment:
      POSTGRES_DB: content_db
      POSTGRES_USER: content_user
      POSTGRES_PASSWORD: ${CONTENT_DB_PASSWORD:-content_pass}
    volumes:
      - content_postgres_data:/var/lib/postgresql/data
    ports:
      - "5433:5432"  # Different host port
    networks:
      - tulio-academy
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U content_user -d content_db"]
      interval: 10s
      timeout: 5s
      retries: 5

  content-api:
    build: .
    container_name: content-api
    environment:
      # Database
      DATABASE_URL: postgresql://content_user:${CONTENT_DB_PASSWORD:-content_pass}@content-postgres:5432/content_db
      
      # External Services
      SYLLABUS_API_URL: http://syllabus-api:8000
      QDRANT_URL: http://qdrant:6333
      QDRANT_COLLECTION: content_items
      
      # OpenAI
      OPENAI_API_KEY: ${OPENAI_API_KEY}
      OPENAI_MODEL_SHORT_NOTES: ${OPENAI_MODEL_SHORT_NOTES:-gpt-4o-mini}
      OPENAI_MODEL_DETAILED: ${OPENAI_MODEL_DETAILED:-gpt-4o}
      OPENAI_MODEL_QA: ${OPENAI_MODEL_QA:-gpt-4o-mini}
      OPENAI_MODEL_PROBLEM: ${OPENAI_MODEL_PROBLEM:-gpt-4o}
      OPENAI_DEFAULT_MODEL: ${OPENAI_DEFAULT_MODEL:-gpt-4o-mini}
      
      # Service Config
      LOG_LEVEL: ${LOG_LEVEL:-INFO}
      ENABLE_METRICS: ${ENABLE_METRICS:-true}
    ports:
      - "8001:8001"
    networks:
      - tulio-academy
    depends_on:
      content-postgres:
        condition: service_healthy
      syllabus-api:
        condition: service_started
    volumes:
      - ./app:/app/app
    command: uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload

  content-frontend:
    build: ./frontend
    container_name: content-frontend
    environment:
      REACT_APP_API_URL: http://localhost:8001
      REACT_APP_SYLLABUS_API_URL: http://localhost:8000
    ports:
      - "3001:3000"
    networks:
      - tulio-academy
    depends_on:
      - content-api
    volumes:
      - ./frontend/src:/app/src
    command: npm start

  # ============================================================================
  # SHARED SERVICES
  # ============================================================================
  
  qdrant:
    image: qdrant/qdrant:latest
    container_name: qdrant
    ports:
      - "6333:6333"
      - "6334:6334"  # gRPC port
    networks:
      - tulio-academy
    volumes:
      - qdrant_data:/qdrant/storage
    environment:
      QDRANT__SERVICE__GRPC_PORT: 6334

  # ============================================================================
  # OPTIONAL: Database Admin Tools
  # ============================================================================
  
  pgadmin:
    image: dpage/pgadmin4
    container_name: pgadmin
    environment:
      PGADMIN_DEFAULT_EMAIL: ${PGADMIN_EMAIL:-admin@tulio.com}
      PGADMIN_DEFAULT_PASSWORD: ${PGADMIN_PASSWORD:-admin}
    ports:
      - "5050:80"
    networks:
      - tulio-academy
    volumes:
      - pgadmin_data:/var/lib/pgadmin

volumes:
  syllabus_postgres_data:
  content_postgres_data:
  qdrant_data:
  pgadmin_data:
```

### Environment Variables (.env)

```bash
# .env file for docker-compose

# ============================================================================
# Database Credentials
# ============================================================================
SYLLABUS_DB_PASSWORD=syllabus_secure_pass
CONTENT_DB_PASSWORD=content_secure_pass

# ============================================================================
# OpenAI Configuration
# ============================================================================
OPENAI_API_KEY=sk-your-api-key-here

# Model selection per content type
OPENAI_MODEL_SHORT_NOTES=gpt-4o-mini
OPENAI_MODEL_DETAILED=gpt-4o
OPENAI_MODEL_QUICK_REF=gpt-4o-mini
OPENAI_MODEL_QA=gpt-4o-mini
OPENAI_MODEL_PROBLEM=gpt-4o
OPENAI_MODEL_FLASHCARD=gpt-4o-mini
OPENAI_DEFAULT_MODEL=gpt-4o-mini

# ============================================================================
# Service Configuration
# ============================================================================
LOG_LEVEL=INFO
ENABLE_METRICS=true

# ============================================================================
# Admin Tools (Optional)
# ============================================================================
PGADMIN_EMAIL=admin@tulio.com
PGADMIN_PASSWORD=admin123
```

### Quick Start Commands

```bash
# Start everything
docker-compose up -d

# Start only content generator (assumes syllabus is running)
docker-compose up -d content-postgres content-api content-frontend

# View logs
docker-compose logs -f content-api
docker-compose logs -f content-frontend

# Stop everything
docker-compose down

# Reset everything (including data)
docker-compose down -v
```

---

## 🎨 Frontend Specifications

### Tech Stack
- **Framework:** React 18+ with TypeScript
- **Styling:** Tailwind CSS + Shadcn UI components
- **State Management:** React Query (TanStack Query) for server state
- **Routing:** React Router v6
- **Forms:** React Hook Form + Zod validation
- **Rich Text:** Slate.js or TipTap for content editing
- **Math Rendering:** KaTeX for LaTeX
- **Code Editor:** Monaco Editor (for JSON editing)
- **Charts:** Recharts for analytics
- **Icons:** Lucide React

### Page Structure

```
src/
├── pages/
│   ├── Dashboard.tsx                 # Overview & metrics
│   ├── ContentLibrary/
│   │   ├── ContentLibrary.tsx        # Browse all content
│   │   ├── ContentDetail.tsx         # View single content
│   │   └── ContentEditor.tsx         # Edit content
│   ├── Generate/
│   │   ├── SingleGenerator.tsx       # Generate single item
│   │   ├── BatchGenerator.tsx        # Generate multiple
│   │   └── GenerationHistory.tsx     # Track generation jobs
│   ├── QuestionBank/
│   │   ├── QuestionBank.tsx          # Browse questions
│   │   ├── QuestionDetail.tsx        # View/edit question
│   │   └── QuestionTypeManager.tsx   # Manage question types
│   ├── Composite/
│   │   ├── ExamBuilder.tsx           # Create exam papers
│   │   ├── CompositeList.tsx         # List exams/worksheets
│   │   └── CompositePreview.tsx      # Preview exam
│   ├── Analytics/
│   │   ├── AnalyticsDashboard.tsx    # Generation metrics
│   │   ├── CostAnalysis.tsx          # Cost tracking
│   │   └── QualityReport.tsx         # Quality metrics
│   └── Settings/
│       ├── ModelSettings.tsx         # OpenAI model config
│       ├── PromptTemplates.tsx       # LLM prompts
│       └── SystemSettings.tsx        # General settings
├── components/
│   ├── ContentRenderer.tsx           # Display content blocks
│   ├── QuestionRenderer.tsx          # Display questions
│   ├── TopicSelector.tsx             # Select topic from syllabus
│   ├── DifficultySelector.tsx        # Select difficulty
│   ├── ContentTypeSelector.tsx       # Select content type
│   ├── GenerationProgress.tsx        # Show generation status
│   ├── QualityIndicator.tsx          # Show quality score
│   └── PreviewModal.tsx              # Preview content
├── hooks/
│   ├── useContentGeneration.ts       # Content generation logic
│   ├── useContentLibrary.ts          # Library management
│   ├── useSyllabusTopics.ts          # Fetch topics from syllabus
│   └── useAnalytics.ts               # Fetch analytics
└── services/
    ├── contentApi.ts                 # Content API client
    ├── syllabusApi.ts                # Syllabus API client
    └── analyticsApi.ts               # Analytics API client
```

---

## 📄 Frontend Pages - Detailed Specifications

### 1. Dashboard (Home Page)

**Purpose:** Overview of content generation system with key metrics

**Layout:**
```
┌─────────────────────────────────────────────────────────────────┐
│ Content Generator Dashboard                    👤 User  ⚙️      │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│ Quick Stats (Cards)                                             │
│ ┌──────────────┐ ┌──────────────┐ ┌──────────────┐            │
│ │ Total Items  │ │ Generated    │ │ Published    │            │
│ │   1,234      │ │ This Week    │ │   890        │            │
│ │              │ │   45         │ │              │            │
│ └──────────────┘ └──────────────┘ └──────────────┘            │
│ ┌──────────────┐ ┌──────────────┐ ┌──────────────┐            │
│ │ Cost Today   │ │ Avg Quality  │ │ Pending      │            │
│ │  $12.45      │ │   0.87       │ │ Review: 23   │            │
│ └──────────────┘ └──────────────┘ └──────────────┘            │
│                                                                  │
│ Quick Actions                                                    │
│ ┌────────────────────────────────────────────────────────────┐ │
│ │ [+ Generate Content] [📊 View Analytics] [📚 Browse Library]│ │
│ └────────────────────────────────────────────────────────────┘ │
│                                                                  │
│ Recent Activity                           Recent Generations    │
│ ┌──────────────────────────┐ ┌──────────────────────────────┐ │
│ │ • Short Notes generated  │ │ Topic          Type    Status │ │
│ │   for "Linear Equations" │ │ Algebra        MCQ     ✓      │ │
│ │   2 mins ago             │ │ Calculus       Notes   ✓      │ │
│ │                          │ │ Geometry       Problem ⏳      │ │
│ │ • Exam paper created     │ └──────────────────────────────┘ │
│ │   "Algebra Mid-term"     │                                   │
│ │   15 mins ago            │  Generation Trend (Chart)        │
│ │                          │ ┌──────────────────────────────┐ │
│ │ • 5 questions reviewed   │ │      ___                     │ │
│ │   30 mins ago            │ │    _/   \__                  │ │
│ └──────────────────────────┘ └──────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

**Features:**
- Real-time metrics
- Quick action buttons
- Activity feed
- Generation trends chart
- Cost overview

**API Calls:**
```typescript
GET /api/v1/analytics/summary
GET /api/v1/analytics/recent-activity
GET /api/v1/analytics/generation-trend?days=7
```

---

### 2. Content Library

**Purpose:** Browse, search, and manage all generated content

**Layout:**
```
┌─────────────────────────────────────────────────────────────────┐
│ Content Library                                                  │
├─────────────────────────────────────────────────────────────────┤
│ 🔍 Search: [_____________]  Filters: [Type▼] [Topic▼] [Status▼]│
│                                                                  │
│ Sidebar                   Content List                           │
│ ┌──────────────┐ ┌──────────────────────────────────────────┐  │
│ │ All Content  │ │ Linear Equations - Short Notes           │  │
│ │   (1,234)    │ │ Topic: Algebra | Grade 10 | Quality: 0.9│  │
│ │              │ │ Generated 2 days ago | Published         │  │
│ │ By Type      │ │ [View] [Edit] [Preview] [•••]           │  │
│ │ □ Short Notes│ ├──────────────────────────────────────────┤  │
│ │   (450)      │ │ Quadratic Formula - MCQ                  │  │
│ │ □ Questions  │ │ Topic: Algebra | Grade 10 | Quality: 0.85│ │
│ │   (380)      │ │ Generated 3 days ago | Draft             │  │
│ │ □ Problems   │ │ [View] [Edit] [Preview] [•••]           │  │
│ │   (250)      │ ├──────────────────────────────────────────┤  │
│ │              │ │ ...more items...                         │  │
│ │ By Topic     │ │                                          │  │
│ │ ▼ Mathematics│ │ Pagination: [<] 1 2 3 ... 10 [>]        │  │
│ │   • Algebra  │ └──────────────────────────────────────────┘  │
│ │   • Calculus │                                               │
│ │ ▼ Physics    │ Bulk Actions: [Publish] [Delete] [Export]    │
│ └──────────────┘                                               │
└─────────────────────────────────────────────────────────────────┘
```

**Features:**
- Advanced search with filters
- Multi-column sorting
- Bulk actions (publish, delete, export)
- Quick preview
- Status indicators (draft, published, archived)
- Quality score badges
- Tag-based filtering

**API Calls:**
```typescript
GET /api/v1/content?
    search=linear&
    content_type=short_notes&
    topic_id=uuid&
    status=published&
    page=1&
    limit=20

PATCH /api/v1/content/bulk
DELETE /api/v1/content/bulk
```

---

### 3. Generate Content (Single)

**Purpose:** Generate a single content item with full control

**Layout:**
```
┌─────────────────────────────────────────────────────────────────┐
│ Generate Content                                     [< Back]    │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│ Step 1: Select Topic                                            │
│ ┌────────────────────────────────────────────────────────────┐ │
│ │ Grade:    [Grade 10 ▼]                                      │ │
│ │ Subject:  [Mathematics ▼]                                   │ │
│ │ Chapter:  [Algebra ▼]                                       │ │
│ │ Topic:    [Linear Equations ▼]                              │ │
│ │                                                              │ │
│ │ Topic Details:                                               │ │
│ │ Linear Equations are equations of the first degree...       │ │
│ │ Learning Objectives: • Solve simple equations...            │ │
│ └────────────────────────────────────────────────────────────┘ │
│                                                                  │
│ Step 2: Content Configuration                                   │
│ ┌────────────────────────────────────────────────────────────┐ │
│ │ Content Type:  [○ Short Notes  ○ MCQ  ● Problem Solving]  │ │
│ │ Difficulty:    [○ Beginner  ● Intermediate  ○ Advanced]   │ │
│ │ Quantity:      [1] item(s)                                  │ │
│ │                                                              │ │
│ │ Advanced Options (Optional):                                 │ │
│ │ ☑ Include hints                                             │ │
│ │ ☑ Include explanation                                       │ │
│ │ ☐ Include common mistakes                                   │ │
│ │ Model: [gpt-4o-mini ▼]                                      │ │
│ │ Word Count: [200-300 words]                                 │ │
│ │                                                              │ │
│ │ Custom Instructions (Optional):                              │ │
│ │ [_____________________________________________]              │ │
│ │ [_____________________________________________]              │ │
│ └────────────────────────────────────────────────────────────┘ │
│                                                                  │
│ Estimated Cost: $0.05 | Est. Time: 15 seconds                  │
│                                                                  │
│                          [Preview Config] [Generate]            │
└─────────────────────────────────────────────────────────────────┘
```

**Generation Progress Modal:**
```
┌─────────────────────────────────────┐
│ Generating Content...               │
│                                     │
│ ✓ Fetching topic details            │
│ ✓ Preparing prompt                  │
│ ⏳ Calling LLM (15s)                │
│ ⏹ Validating format                 │
│ ⏹ Calculating quality               │
│ ⏹ Storing in database               │
│                                     │
│ [████████░░░░░] 60%                 │
│                                     │
│         [Cancel Generation]         │
└─────────────────────────────────────┘
```

**Success View:**
```
┌─────────────────────────────────────────────────────────────────┐
│ ✓ Content Generated Successfully!                               │
│                                                                  │
│ Quality Score: ⭐⭐⭐⭐⭐ (0.92)                                 │
│ Cost: $0.048 | Time: 14 seconds                                 │
│                                                                  │
│ Preview:                                                         │
│ ┌────────────────────────────────────────────────────────────┐ │
│ │ Linear Equations - Problem                                  │ │
│ │                                                              │ │
│ │ Solve for x: 3x + 7 = 22                                    │ │
│ │                                                              │ │
│ │ [Show Hints] [Show Solution]                                │ │
│ └────────────────────────────────────────────────────────────┘ │
│                                                                  │
│ Actions:                                                         │
│ [✓ Publish] [✏️ Edit] [🔄 Regenerate] [👁️ Full Preview] [✕ Delete]│
│                                                                  │
│ [Generate Another] [Back to Library]                            │
└─────────────────────────────────────────────────────────────────┘
```

**Features:**
- Hierarchical topic selection (connects to syllabus)
- Real-time cost estimation
- Custom instructions support
- Generation progress tracking
- Immediate preview with quality score
- Quick actions (publish, edit, regenerate)

**API Calls:**
```typescript
// Fetch topics from syllabus
GET /api/v1/syllabus/topics/search?grade=X&subject=Y&chapter=Z

// Generate content
POST /api/v1/content/generate
{
  "topic_id": "uuid",
  "content_type": "problem_solving",
  "difficulty_level": "intermediate",
  "include_hints": true,
  "custom_instructions": "Focus on real-world applications"
}

// Poll for status (if async)
GET /api/v1/generation/status/{job_id}
```

---

### 4. Batch Generator

**Purpose:** Generate multiple content items at once

**Layout:**
```
┌─────────────────────────────────────────────────────────────────┐
│ Batch Content Generator                                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│ Batch Configuration                                              │
│ ┌────────────────────────────────────────────────────────────┐ │
│ │ Mode: [● Multiple topics  ○ Single topic, multiple types]  │ │
│ └────────────────────────────────────────────────────────────┘ │
│                                                                  │
│ Select Topics (Drag to reorder)                                 │
│ ┌────────────────────────────────────────────────────────────┐ │
│ │ ☑ Grade 10 > Mathematics > Algebra > Linear Equations      │ │
│ │ ☑ Grade 10 > Mathematics > Algebra > Quadratic Equations   │ │
│ │ ☑ Grade 10 > Physics > Motion > Velocity                   │ │
│ │ [+ Add Topics]                              Selected: 3     │ │
│ └────────────────────────────────────────────────────────────┘ │
│                                                                  │
│ Content Types (Select multiple)                                 │
│ ┌────────────────────────────────────────────────────────────┐ │
│ │ ☑ Short Notes      ☑ MCQ (Single)     ☐ Long Answer       │ │
│ │ ☐ Detailed Notes   ☑ MCQ (Multiple)   ☑ Problem Solving   │ │
│ │ ☑ Quick Reference  ☑ Short Answer     ☐ Fill Blanks       │ │
│ └────────────────────────────────────────────────────────────┘ │
│                                                                  │
│ Difficulty Distribution                                         │
│ ┌────────────────────────────────────────────────────────────┐ │
│ │ Beginner:      [███░░░░░░░] 30%                            │ │
│ │ Intermediate:  [█████░░░░░] 50%                            │ │
│ │ Advanced:      [██░░░░░░░░] 20%                            │ │
│ └────────────────────────────────────────────────────────────┘ │
│                                                                  │
│ Generation Summary                                              │
│ Total items to generate: 45                                     │
│ Estimated cost: $2.50                                           │
│ Estimated time: 5-10 minutes                                    │
│                                                                  │
│                    [Save as Template] [Generate Batch]          │
└─────────────────────────────────────────────────────────────────┘
```

**Batch Progress View:**
```
┌─────────────────────────────────────────────────────────────────┐
│ Batch Generation in Progress...                     [Minimize]   │
│                                                                  │
│ Progress: [████████████░░░░] 32/45 (71%)                        │
│                                                                  │
│ Status:                                                          │
│ ✓ Completed: 30                                                 │
│ ⏳ In Progress: 2                                                │
│ ⏹ Queued: 13                                                     │
│ ✗ Failed: 2                                                      │
│                                                                  │
│ Current: Generating MCQ for "Quadratic Equations"...            │
│                                                                  │
│ Stats:                                                           │
│ Total Cost: $1.84 / $2.50                                       │
│ Avg Quality: 0.88                                                │
│ Time Elapsed: 6m 23s                                            │
│                                                                  │
│ Recent Completions:                                              │
│ ✓ Linear Equations - Short Notes (Quality: 0.91)               │
│ ✓ Linear Equations - MCQ Single (Quality: 0.87)                │
│ ✗ Velocity - Problem (Failed: Timeout)                          │
│                                                                  │
│              [Pause] [Cancel] [View Details]                    │
└─────────────────────────────────────────────────────────────────┘
```

**Features:**
- Bulk topic selection
- Multiple content types per topic
- Difficulty distribution control
- Parallel generation with progress tracking
- Pause/resume capability
- Template saving for repeated batches
- Detailed success/failure reporting

**API Calls:**
```typescript
POST /api/v1/generation/batch
{
  "topics": ["topic-uuid-1", "topic-uuid-2"],
  "content_types": ["short_notes", "mcq_single", "problem_solving"],
  "difficulty_distribution": {
    "beginner": 30,
    "intermediate": 50,
    "advanced": 20
  },
  "count_per_combination": 1
}

// Returns batch job ID
GET /api/v1/generation/batch/{batch_id}/status
GET /api/v1/generation/batch/{batch_id}/results
```

---

### 5. Content Editor

**Purpose:** Edit and refine generated content

**Layout:**
```
┌─────────────────────────────────────────────────────────────────┐
│ Edit Content                    [Save] [Preview] [Discard]      │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│ Metadata                                  Version History        │
│ ┌───────────────────────────────┐ ┌──────────────────────────┐ │
│ │ Title: [Linear Equations Q1] │ │ v3 (Current) - 2 mins ago│ │
│ │ Topic: Linear Equations       │ │ v2 - 1 hour ago          │ │
│ │ Type:  MCQ Single Answer      │ │ v1 - 2 days ago          │ │
│ │ Difficulty: [Intermediate ▼]  │ │ [View] [Restore]         │ │
│ │ Marks: [1.0]                  │ └──────────────────────────┘ │
│ │ Status: [Draft ▼]             │                               │
│ │ Quality: ⭐⭐⭐⭐ (0.85)       │                               │
│ └───────────────────────────────┘                               │
│                                                                  │
│ Question Editor                                                  │
│ ┌────────────────────────────────────────────────────────────┐ │
│ │ [B] [I] [U] [≡] [∑] [🔗] [📷]        [Visual|JSON]       │ │
│ │                                                              │ │
│ │ What is the solution to 2x + 4 = 10?                        │ │
│ │                                                              │ │
│ │ Options:                                                     │ │
│ │ ○ x = 2                              [⌫]                    │ │
│ │ ● x = 3  ← Correct answer           [⌫]                    │ │
│ │ ○ x = 4                              [⌫]                    │ │
│ │ ○ x = 5                              [⌫]                    │ │
│ │ [+ Add Option]                                               │ │
│ │                                                              │ │
│ │ Hints:                                                       │ │
│ │ 1. Start by isolating the term with x                       │ │
│ │ 2. Subtract 4 from both sides first                         │ │
│ │ [+ Add Hint]                                                 │ │
│ └────────────────────────────────────────────────────────────┘ │
│                                                                  │
│ Answer & Explanation                                            │
│ ┌────────────────────────────────────────────────────────────┐ │
│ │ Correct Answer: Option 2 (x = 3)                            │ │
│ │                                                              │ │
│ │ Explanation:                                                 │ │
│ │ 1. Subtract 4 from both sides: 2x = 6                       │ │
│ │ 2. Divide both sides by 2: x = 3                            │ │
│ │                                                              │ │
│ │ Common Mistakes:                                             │ │
│ │ • Choosing x = 2: Forgot to divide by 2                     │ │
│ │ • Choosing x = 5: Added instead of subtracting              │ │
│ └────────────────────────────────────────────────────────────┘ │
│                                                                  │
│ Tags: [Algebra] [Equations] [Basic] [+]                        │
│                                                                  │
│                    [Cancel] [Save Draft] [Publish]              │
└─────────────────────────────────────────────────────────────────┘
```

**Features:**
- Rich text editor with LaTeX support
- Visual and JSON editing modes
- Version history with restore
- Quality score updates on save
- Tag management
- Real-time preview
- Validation warnings

**API Calls:**
```typescript
GET /api/v1/content/{id}
PUT /api/v1/content/{id}
GET /api/v1/content/{id}/versions
POST /api/v1/content/{id}/restore/{version_id}
```

---

### 6. Question Bank

**Purpose:** Manage and organize questions for reuse

**Layout:**
```
┌─────────────────────────────────────────────────────────────────┐
│ Question Bank                          [+ Add Question Type]     │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│ Filters:  Type: [All ▼] Topic: [All ▼] Difficulty: [All ▼]     │
│                                                                  │
│ Question Types Overview                                          │
│ ┌──────────────────────────────────────────────────────────┐   │
│ │ Type                Count  Avg Quality  Auto-gradable    │   │
│ │ ─────────────────────────────────────────────────────────│   │
│ │ MCQ (Single)          245      0.87          ✓           │   │
│ │ MCQ (Multiple)        130      0.85          ✓           │   │
│ │ Short Answer          180      0.89          ✓           │   │
│ │ Long Answer            95      0.82          ✗           │   │
│ │ Problem Solving       150      0.91          Partial     │   │
│ │ Fill in Blanks         78      0.86          ✓           │   │
│ │ True/False            120      0.90          ✓           │   │
│ │ Matching               45      0.84          ✓           │   │
│ │ Numerical              67      0.88          ✓           │   │
│ └──────────────────────────────────────────────────────────┘   │
│                                                                  │
│ Questions List                                                   │
│ ┌────────────────────────────────────────────────────────────┐ │
│ │ ☐ What is the solution to 2x + 4 = 10?                     │ │
│ │    MCQ Single | Algebra | Intermediate | Quality: 0.87     │ │
│ │    Used in: 3 exams | Last used: 2 days ago               │ │
│ │    [View] [Edit] [Clone] [Add to Exam]                     │ │
│ ├────────────────────────────────────────────────────────────┤ │
│ │ ☐ Solve the quadratic equation: x² - 5x + 6 = 0           │ │
│ │    Problem Solving | Algebra | Advanced | Quality: 0.92    │ │
│ │    Used in: 1 exam | Last used: 1 week ago                │ │
│ │    [View] [Edit] [Clone] [Add to Exam]                     │ │
│ ├────────────────────────────────────────────────────────────┤ │
│ │ ...more questions...                                        │ │
│ └────────────────────────────────────────────────────────────┘ │
│                                                                  │
│ Bulk Actions: [☐ Select All] [Export] [Delete] [Tag]           │
└─────────────────────────────────────────────────────────────────┘
```

**Features:**
- Question type statistics
- Usage tracking (which exams use this question)
- Clone questions for variations
- Quick add to exam builder
- Export questions (JSON, CSV)
- Tag-based organization

---

### 7. Exam Builder

**Purpose:** Create exam papers from question bank

**Layout:**
```
┌─────────────────────────────────────────────────────────────────┐
│ Exam Builder - "Grade 10 Algebra Mid-term"          [Auto Fill] │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│ Exam Configuration                                               │
│ ┌────────────────────────────────────────────────────────────┐ │
│ │ Title: [Grade 10 Algebra Mid-term Exam________]            │ │
│ │ Topics: [Linear Equations] [Quadratic Equations] [+]       │ │
│ │ Total Marks: [50] Duration: [90] minutes                    │ │
│ │ Passing Marks: [25] (50%)                                   │ │
│ └────────────────────────────────────────────────────────────┘ │
│                                                                  │
│ Question Selection         │ Selected Questions                 │
│ ┌────────────────────────┐ │ ┌──────────────────────────────┐ │
│ │ Search Question Bank:  │ │ │ Section A: MCQ (10 marks)    │ │
│ │ [_____________]        │ │ │ 1. [MCQ] Linear eq... (1m)  │ │
│ │                        │ │ │ 2. [MCQ] Quadratic... (1m)  │ │
│ │ Filters:               │ │ │ 3. [MCQ] Factoring... (1m)  │ │
│ │ Type: [MCQ Single ▼]   │ │ │ ... (7 more)               │ │
│ │ Topic: [Algebra ▼]     │ │ │                             │ │
│ │ Difficulty: [All ▼]    │ │ │ Section B: Short (10 marks) │ │
│ │                        │ │ │ 11. [Short] Solve... (2m)   │ │
│ │ Available Questions:   │ │ │ 12. [Short] Find... (2m)    │ │
│ │ ☐ What is the solution │ │ │ ... (3 more)               │ │
│ │   to 2x + 4 = 10?      │ │ │                             │ │
│ │   MCQ | Easy | 1m      │ │ │ Section C: Problems (15m)   │ │
│ │   [+ Add]              │ │ │ 16. [Problem] Word... (5m)  │ │
│ │                        │ │ │ ... (2 more)               │ │
│ │ ☐ Solve x² - 5x + 6    │ │ │                             │ │
│ │   Problem | Hard | 5m  │ │ │ Total: 18 questions, 35m    │ │
│ │   [+ Add]              │ │ │ Need: 15 more marks        │ │
│ └────────────────────────┘ │ └──────────────────────────────┘ │
│                            │ [Reorder] [Remove] [Settings]    │
│                                                                  │
│ Auto-fill Options                                                │
│ ┌────────────────────────────────────────────────────────────┐ │
│ │ Generate remaining questions automatically:                 │ │
│ │ Need: 15 marks | Types: [MCQ] [Short] [Problem]            │ │
│ │ Difficulty: [Easy: 30%] [Medium: 50%] [Hard: 20%]          │ │
│ │                                    [Auto-fill Questions]    │ │
│ └────────────────────────────────────────────────────────────┘ │
│                                                                  │
│          [Save Draft] [Preview Exam] [Publish]                  │
└─────────────────────────────────────────────────────────────────┘
```

**Features:**
- Drag-and-drop question ordering
- Section management
- Automatic mark calculation
- Auto-fill remaining questions
- Question preview
- Instructions editor
- Difficulty balance indicator
- Export to PDF

**API Calls:**
```typescript
POST /api/v1/composite/create
PUT /api/v1/composite/{id}
GET /api/v1/composite/{id}/preview
POST /api/v1/composite/{id}/auto-fill
```

---

### 8. Analytics Dashboard

**Purpose:** Track generation metrics, costs, and quality

**Layout:**
```
┌─────────────────────────────────────────────────────────────────┐
│ Analytics Dashboard                     📅 Last 30 Days ▼       │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│ Cost Overview                                                    │
│ ┌────────────────────────────────────────────────────────────┐ │
│ │ Total Cost: $156.78          Daily Avg: $5.23              │ │
│ │                                                              │ │
│ │ Cost Trend:                                                  │ │
│ │  $                                                           │ │
│ │  10│    *                                                    │ │
│ │   8│   **  *                                                 │ │
│ │   6│  *  ** *  *                                             │ │
│ │   4│ *  *  * ** *                                            │ │
│ │   2│*  *  *  *  **                                           │ │
│ │   0└──────────────────────────                              │ │
│ │     Oct 1    Oct 10   Oct 20   Oct 30                       │ │
│ │                                                              │ │
│ │ By Content Type:                                             │ │
│ │ Short Notes:    $45.20 (29%)  ████████▓░░░░░░░░░░          │ │
│ │ MCQ:            $38.50 (25%)  ███████░░░░░░░░░░░░          │ │
│ │ Problem Solve:  $52.30 (33%)  █████████▓░░░░░░░░          │ │
│ │ Others:         $20.78 (13%)  ████░░░░░░░░░░░░░░          │ │
│ └────────────────────────────────────────────────────────────┘ │
│                                                                  │
│ Generation Statistics                Quality Metrics            │
│ ┌───────────────────────────┐ ┌──────────────────────────────┐ │
│ │ Total Generated: 1,234    │ │ Average Quality: 0.87        │ │
│ │ Success Rate: 96.5%       │ │                              │ │
│ │ Avg Time: 18 seconds      │ │ Quality Distribution:        │ │
│ │                           │ │ Excellent (0.9+): 45%        │ │
│ │ By Type:                  │ │ Good (0.8-0.9):  38%        │ │
│ │ ▓▓▓▓▓▓▓░░ Short Notes     │ │ Fair (0.7-0.8):  12%        │ │
│ │ ▓▓▓▓▓░░░░ MCQ             │ │ Poor (<0.7):      5%        │ │
│ │ ▓▓▓▓░░░░░ Problems        │ │                              │ │
│ └───────────────────────────┘ └──────────────────────────────┘ │
│                                                                  │
│ Topic Coverage                    Model Usage                   │
│ ┌───────────────────────────┐ ┌──────────────────────────────┐ │
│ │ Top Topics:               │ │ gpt-4o-mini:    850 (69%)   │ │
│ │ 1. Linear Equations  145  │ │ gpt-4o:         320 (26%)   │ │
│ │ 2. Quadratic Eqs     132  │ │ gpt-4:           64  (5%)   │ │
│ │ 3. Velocity          98   │ │                              │ │
│ │ 4. Photosynthesis    87   │ │ Avg Cost per Model:          │ │
│ │ 5. Cell Structure    76   │ │ gpt-4o-mini: $0.08          │ │
│ │                           │ │ gpt-4o:      $0.15          │ │
│ │ Coverage: 156/500 topics  │ │ gpt-4:       $0.42          │ │
│ │ [View All]                │ │ [Optimize Models]            │ │
│ └───────────────────────────┘ └──────────────────────────────┘ │
│                                                                  │
│                    [Export Report] [Schedule Email]              │
└─────────────────────────────────────────────────────────────────┘
```

**Features:**
- Cost tracking and trends
- Generation statistics
- Quality metrics
- Topic coverage
- Model usage comparison
- Export reports (PDF, CSV)
- Email scheduling

**API Calls:**
```typescript
GET /api/v1/analytics/costs?start_date=2025-10-01&end_date=2025-10-30
GET /api/v1/analytics/generation-stats
GET /api/v1/analytics/quality-metrics
GET /api/v1/analytics/topic-coverage
GET /api/v1/analytics/model-usage
```

---

### 9. Settings

**Purpose:** Configure system behavior and LLM settings

**Layout:**
```
┌─────────────────────────────────────────────────────────────────┐
│ Settings                                                         │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│ Sidebar              Content                                     │
│ ┌──────────────┐ ┌──────────────────────────────────────────┐  │
│ │ ● LLM Models │ │ OpenAI Model Configuration               │  │
│ │              │ │                                          │  │
│ │ ○ Prompts    │ │ API Key: [sk-***************] [Test]   │  │
│ │              │ │                                          │  │
│ │ ○ Validation │ │ Model Selection:                         │  │
│ │              │ │ Content Type      Model          Cost    │  │
│ │ ○ Quality    │ │ Short Notes     [gpt-4o-mini▼]  $0.08  │  │
│ │              │ │ Detailed Notes  [gpt-4o ▼]      $0.15  │  │
│ │ ○ General    │ │ Quick Reference [gpt-4o-mini▼]  $0.08  │  │
│ │              │ │ MCQ Questions   [gpt-4o-mini▼]  $0.08  │  │
│ └──────────────┘ │ Problem Solving [gpt-4o ▼]      $0.15  │  │
│                  │ Long Answer     [gpt-4o ▼]      $0.15  │  │
│                  │                                          │  │
│                  │ Advanced Settings:                        │  │
│                  │ Temperature:      [0.7___________]       │  │
│                  │ Max Tokens:       [2000__________]       │  │
│                  │ Timeout (sec):    [60____________]       │  │
│                  │                                          │  │
│                  │ Cost Limits:                             │  │
│                  │ ☑ Enable daily cost limit: [$50_____]   │  │
│                  │ ☑ Alert at 80% of limit                 │  │
│                  │                                          │  │
│                  │           [Save Changes] [Reset]         │  │
│                  └──────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🔌 Backend API Specifications

### Core Endpoints Summary

```typescript
// ============================================================================
// CONTENT MANAGEMENT
// ============================================================================

// List all content with filters
GET /api/v1/content?
    search=string
    content_type=string
    topic_id=uuid
    status=string
    difficulty=string
    page=int
    limit=int

// Get single content (with or without answer)
GET /api/v1/content/{id}?include_answer=boolean

// Update content
PUT /api/v1/content/{id}

// Delete content
DELETE /api/v1/content/{id}

// Bulk operations
PATCH /api/v1/content/bulk
DELETE /api/v1/content/bulk

// ============================================================================
// CONTENT GENERATION
// ============================================================================

// Generate single content
POST /api/v1/content/generate
{
  "topic_id": "uuid",  // OR hierarchical search
  "grade": "Grade 10",
  "subject": "Mathematics",
  "chapter": "Algebra",
  "topic": "Linear Equations",
  
  "content_type": "mcq_single",
  "difficulty_level": "intermediate",
  "include_hints": true,
  "custom_instructions": "string"
}

// Batch generation
POST /api/v1/generation/batch
{
  "topics": ["uuid1", "uuid2"],
  "content_types": ["short_notes", "mcq_single"],
  "difficulty_distribution": {
    "beginner": 30,
    "intermediate": 50,
    "advanced": 20
  }
}

// Get batch status
GET /api/v1/generation/batch/{batch_id}/status

// Get batch results
GET /api/v1/generation/batch/{batch_id}/results

// ============================================================================
// COMPOSITE CONTENT (Exam Papers)
// ============================================================================

// Create exam/worksheet
POST /api/v1/composite/create

// List exams
GET /api/v1/composite?type=exam_paper

// Get exam details
GET /api/v1/composite/{id}?mode=student|teacher

// Auto-fill exam with questions
POST /api/v1/composite/{id}/auto-fill

// Preview exam
GET /api/v1/composite/{id}/preview

// ============================================================================
// ANALYTICS
// ============================================================================

// Dashboard summary
GET /api/v1/analytics/summary

// Cost analysis
GET /api/v1/analytics/costs?start_date=date&end_date=date

// Generation stats
GET /api/v1/analytics/generation-stats

// Quality metrics
GET /api/v1/analytics/quality-metrics

// Topic coverage
GET /api/v1/analytics/topic-coverage

// Model usage
GET /api/v1/analytics/model-usage

// ============================================================================
// SYLLABUS INTEGRATION
// ============================================================================

// Search topics (proxied from syllabus service)
GET /api/v1/syllabus/topics/search?
    grade=string
    subject=string
    chapter=string
    topic=string

// Get topic details
GET /api/v1/syllabus/topics/{id}

// ============================================================================
// SYSTEM
// ============================================================================

// Health check
GET /api/v1/health

// System settings
GET /api/v1/settings
PUT /api/v1/settings
```

---

## 📅 Implementation Timeline

### Phase 1: Foundation (Weeks 1-2)

**Backend:**
- ✅ Project setup (FastAPI, Docker, PostgreSQL)
- ✅ Database schema implementation
- ✅ Syllabus client integration
- ✅ Basic content CRUD APIs
- ✅ Health check endpoint

**Frontend:**
- ✅ Project setup (React, TypeScript, Tailwind)
- ✅ Dashboard page (basic)
- ✅ Content Library page (list view)
- ✅ Navigation and layout

**Deliverable:** Basic system with content listing

---

### Phase 2: Content Generation (Weeks 3-4)

**Backend:**
- ✅ LLM service integration (OpenAI with **Structured Outputs** - see [OPENAI_INTEGRATION.md](./OPENAI_INTEGRATION.md))
- ✅ Content generation endpoint
- ✅ Validation service
- ✅ Quality scoring
- ✅ 3 question types (MCQ single, short answer, problem)

**Frontend:**
- ✅ Generate Content page
- ✅ Topic selector component
- ✅ Generation progress tracking
- ✅ Content preview
- ✅ ContentRenderer component

**Deliverable:** Can generate and preview basic content

---

### Phase 3: Content Management (Weeks 5-6)

**Backend:**
- ✅ Content versioning
- ✅ Search and filtering
- ✅ Bulk operations
- ✅ Qdrant integration

**Frontend:**
- ✅ Content Editor
- ✅ Advanced search/filters
- ✅ Bulk actions
- ✅ Version history UI

**Deliverable:** Full content management capabilities

---

### Phase 4: Question Bank & More Types (Weeks 7-8)

**Backend:**
- ✅ Question type definitions
- ✅ 6 more question types
- ✅ Question bank APIs

**Frontend:**
- ✅ Question Bank page
- ✅ Question type renderers
- ✅ Question editor variants

**Deliverable:** Complete question bank system

---

### Phase 5: Composite Content (Weeks 9-10)

**Backend:**
- ✅ Composite content APIs
- ✅ Auto-fill logic
- ✅ Exam generation

**Frontend:**
- ✅ Exam Builder
- ✅ Composite preview
- ✅ Export to PDF

**Deliverable:** Exam creation capability

---

### Phase 6: Batch & Analytics (Weeks 11-12)

**Backend:**
- ✅ Batch generation system
- ✅ Analytics APIs
- ✅ Cost tracking

**Frontend:**
- ✅ Batch Generator
- ✅ Analytics Dashboard
- ✅ Charts and reports

**Deliverable:** Production-ready system

---

### Phase 7: Polish & Deploy (Weeks 13-14)

- ✅ Settings page
- ✅ Error handling
- ✅ Loading states
- ✅ Responsive design
- ✅ Testing
- ✅ Documentation
- ✅ Deployment

**Deliverable:** Deployed production system

---

## 🚀 Getting Started

### Quick Setup

```bash
# Clone repository
git clone <repo-url>
cd content

# Set up environment
cp .env.example .env
# Edit .env with your OpenAI API key and other configs

# Start all services
docker-compose up -d

# Wait for services to be healthy
docker-compose ps

# Run migrations
docker-compose exec content-api alembic upgrade head

# Access applications
# Frontend: http://localhost:3001
# Backend API: http://localhost:8001/docs
# PgAdmin: http://localhost:5050
```

### Development Workflow

```bash
# Start in development mode
docker-compose up

# Backend logs
docker-compose logs -f content-api

# Frontend logs
docker-compose logs -f content-frontend

# Run backend tests
docker-compose exec content-api pytest

# Run frontend tests
docker-compose exec content-frontend npm test

# Database migrations
docker-compose exec content-api alembic revision --autogenerate -m "description"
docker-compose exec content-api alembic upgrade head
```

---

## 📚 Summary

### What You Get

1. **Complete content generation system** for internal use
2. **9 frontend pages** covering all functionality
3. **Integrated Docker setup** with syllabus system
4. **RESTful API** for future learning app integration
5. **Analytics and cost tracking** for optimization
6. **Extensible architecture** for adding content types

### Next Steps

1. Review this implementation plan
2. Set up development environment
3. Start with Phase 1 (Foundation)
4. Iterate through phases
5. Deploy to production

The content generated by this system will be consumed by a separate learning application via API, keeping concerns clearly separated.

---

**Ready to build! 🚀**
