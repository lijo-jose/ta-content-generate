# Content Generation System - Visual Overview

## 🎯 The Big Picture

```
┌─────────────────────────────────────────────────────────────────┐
│                    EDUCATIONAL CONTENT SYSTEM                    │
│                                                                   │
│  Syllabus Topics → LLM Generation → Validated Content → Display │
└─────────────────────────────────────────────────────────────────┘
```

## 📊 System Architecture

```
┌──────────────────────────────────────────────────────────────────────┐
│                          CLIENT LAYER                                 │
│                 (React App with ContentRenderer)                      │
└────────────────────────────────┬─────────────────────────────────────┘
                                 │ HTTP REST API
                                 ▼
┌──────────────────────────────────────────────────────────────────────┐
│                     CONTENT GENERATION API                            │
│                        (FastAPI - Port 8001)                          │
│  ┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓  │
│  ┃  API Endpoints Layer                                          ┃  │
│  ┃  • POST /content/generate    • GET /content/search           ┃  │
│  ┃  • GET  /content/{id}        • GET /metrics/costs            ┃  │
│  ┣━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┫  │
│  ┃  Service Layer                                                ┃  │
│  ┃  • LLM Generation Service    • Content Validation Service    ┃  │
│  ┃  • Qdrant Service            • Syllabus Integration Service  ┃  │
│  ┃  • Metrics Service            • Embedding Service            ┃  │
│  ┣━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┫  │
│  ┃  Validation Pipeline                                          ┃  │
│  ┃  JSON → ContentRenderer Schema → LaTeX → Quality Score       ┃  │
│  ┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛  │
└────────────────────────────────┬─────────────────────────────────────┘
                                 │
                    ┌────────────┴────────────┐
                    │                         │
                    ▼                         ▼
┌─────────────────────────────────┐  ┌──────────────────────────┐
│     PostgreSQL Database         │  │    Qdrant Vector DB      │
│     (Port 5432)                 │  │    (Port 6333)           │
│                                 │  │                          │
│  EXISTING (from syllabus):      │  │  NEW COLLECTION:         │
│  ┌─────────────────────────┐   │  │  ┌─────────────────────┐ │
│  │ • grades                │   │  │  │ • content_items     │ │
│  │ • subjects              │   │  │  │   (1536-dim vectors)│ │
│  │ • chapters              │   │  │  │   semantic search   │ │
│  │ • topics                │   │  │  └─────────────────────┘ │
│  └─────────────────────────┘   │  │                          │
│                                 │  │  EXISTING:               │
│  NEW (content system):          │  │  ┌─────────────────────┐ │
│  ┌─────────────────────────┐   │  │  │ • syllabus_topics   │ │
│  │ • content_items         │   │  │  │   (topic content)   │ │
│  │ • content_versions      │   │  │  └─────────────────────┘ │
│  │ • generation_requests   │   │  │                          │
│  │ • generation_metrics    │   │  └──────────────────────────┘
│  └─────────────────────────┘   │
└─────────────────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────────────────────────┐
│                 EXTERNAL SERVICES                            │
│  ┌──────────────────────┐  ┌──────────────────────────┐   │
│  │   OpenAI API         │  │   Syllabus API           │   │
│  │  • LLM Generation    │  │  • GET /topics/{id}      │   │
│  │    (model from env)  │  │  • Topic metadata        │   │
│  │  • Embeddings        │  │  (Port 8000)             │   │
│  │  (text-embed-3)      │  │                          │   │
│  └──────────────────────┘  └──────────────────────────┘   │
│                                                             │
│  Models configured via environment variables:               │
│  • OPENAI_MODEL_SHORT_NOTES=gpt-4o-mini                    │
│  • OPENAI_MODEL_DETAILED=gpt-4o                            │
│  • OPENAI_DEFAULT_MODEL=gpt-4o-mini                        │
└─────────────────────────────────────────────────────────────┘
```

## 🔄 Content Generation Flow

```
Step 1: Request Received
┌────────────────────────────┐
│ POST /content/generate     │
│ {                          │
│   topic_id: "uuid",        │
│   content_type: "qa_pair", │
│   difficulty: "medium"     │
│ }                          │
└──────────┬─────────────────┘
           │
           ▼
Step 2: Fetch Topic Data
┌────────────────────────────┐
│ Call Syllabus API          │
│ GET /topics/{topic_id}     │
│                            │
│ Returns:                   │
│ - Topic name               │
│ - Chapter context          │
│ - Subject context          │
│ - Existing content         │
└──────────┬─────────────────┘
           │
           ▼
Step 3: Select & Render Prompt
┌────────────────────────────┐
│ Load prompt template       │
│ (prompts/qa_pair.py)       │
│                            │
│ Determine model:           │
│ config.get_model_for_      │
│   content_type("qa_pair")  │
│ → Returns: gpt-4o-mini     │
│   (from env config)        │
│                            │
│ Inject context:            │
│ - Topic metadata           │
│ - Content type specs       │
│ - Format examples          │
│ - ContentRenderer guide    │
└──────────┬─────────────────┘
           │
           ▼
Step 4: Call LLM
┌────────────────────────────┐
│ OpenAI API                 │
│ Model: gpt-4o-mini         │
│   (from env config)        │
│ Prompt: [rendered]         │
│                            │
│ Response:                  │
│ JSON array of blocks       │
└──────────┬─────────────────┘
           │
           ▼
Step 5: Validation Pipeline
┌────────────────────────────┐
│ Stage 1: JSON Structure    │✓
│ • Valid JSON?              │
│ • Is it an array?          │
├────────────────────────────┤
│ Stage 2: Schema Validation │✓
│ • All blocks have type?    │
│ • Required fields present? │
├────────────────────────────┤
│ Stage 3: LaTeX Validation  │✓
│ • Can KaTeX parse math?    │
│ • Delimiters balanced?     │
├────────────────────────────┤
│ Stage 4: Quality Checks    │✓
│ • Length appropriate?      │
│ • Complexity matches?      │
└──────────┬─────────────────┘
           │
           ▼
Step 6: Calculate Scores
┌────────────────────────────┐
│ Quality Score Calculation  │
│                            │
│ Format Valid:      1.0     │
│ LaTeX Valid:       1.0     │
│ Length Match:      0.9     │
│ Complexity Match:  0.8     │
│ ─────────────────────      │
│ Overall Score:     0.93    │
└──────────┬─────────────────┘
           │
           ▼
Step 7: Store in PostgreSQL
┌────────────────────────────┐
│ INSERT INTO content_items  │
│ {                          │
│   id: uuid,                │
│   topic_id: uuid,          │
│   content_type: "qa_pair", │
│   content_blocks: [JSON],  │
│   quality_score: 0.93,     │
│   model_used: "gpt-4o-mini"│
│     (actual from config),  │
│   tokens_used: 1200,       │
│   cost: 0.036,             │
│   ...                      │
│ }                          │
└──────────┬─────────────────┘
           │
           ▼
Step 8: Generate Embedding
┌────────────────────────────┐
│ OpenAI Embeddings API      │
│ text-embedding-3-small     │
│                            │
│ Input: Rendered content    │
│ Output: 1536-dim vector    │
└──────────┬─────────────────┘
           │
           ▼
Step 9: Store in Qdrant
┌────────────────────────────┐
│ qdrant.upsert(             │
│   collection: "content_...",│
│   points: [{               │
│     id: uuid,              │
│     vector: [1536 floats], │
│     payload: {             │
│       topic_id, type,      │
│       title, preview, ...  │
│     }                      │
│   }]                       │
│ )                          │
└──────────┬─────────────────┘
           │
           ▼
Step 10: Log Request
┌────────────────────────────┐
│ INSERT INTO                │
│   generation_requests      │
│ {                          │
│   topic_id, content_type,  │
│   model, tokens, cost,     │
│   status: "success",       │
│   latency_ms: 3200         │
│ }                          │
└──────────┬─────────────────┘
           │
           ▼
Step 11: Return Response
┌────────────────────────────┐
│ {                          │
│   content_item_id: "uuid", │
│   content_blocks: [...],   │
│   metadata: {              │
│     quality_score: 0.93,   │
│     tokens_used: 1200,     │
│     cost: 0.036            │
│   }                        │
│ }                          │
└────────────────────────────┘
```

## 📝 Content Block Format

```
ContentRenderer Format
═══════════════════════

Every content item is stored as:
content_blocks: JSONB = [
  { /* Block 1 */ },
  { /* Block 2 */ },
  { /* Block 3 */ }
]

Block Types Available:
┌────────────────────────────────────────────────────────┐
│ STRUCTURE BLOCKS                                       │
├────────────────────────────────────────────────────────┤
│ • heading     - Titles (h1-h6)                        │
│ • paragraph   - Regular text                          │
│ • text        - Plain text                            │
├────────────────────────────────────────────────────────┤
│ CONTENT BLOCKS                                         │
├────────────────────────────────────────────────────────┤
│ • mixed       - Text with inline math $...$           │
│ • markdown    - Full markdown with optional math      │
│ • math        - LaTeX equations (block/inline)        │
├────────────────────────────────────────────────────────┤
│ COLLECTION BLOCKS                                      │
├────────────────────────────────────────────────────────┤
│ • list        - Ordered/unordered lists               │
│ • code        - Code blocks with syntax highlight     │
├────────────────────────────────────────────────────────┤
│ SPECIAL BLOCKS                                         │
├────────────────────────────────────────────────────────┤
│ • html        - Sanitized HTML (chemistry formulas)   │
│ • svg         - SVG graphics and diagrams             │
├────────────────────────────────────────────────────────┤
│ LAYOUT BLOCKS                                          │
├────────────────────────────────────────────────────────┤
│ • columns     - Simple multi-column layout            │
│ • grid        - Advanced grid with cell spanning      │
└────────────────────────────────────────────────────────┘

Example Content Item:
{
  "id": "content-uuid-1",
  "topic_id": "topic-uuid-1",
  "content_type": "short_notes",
  "content_blocks": [
    {
      "type": "heading",
      "level": 2,
      "content": "Linear Equations"
    },
    {
      "type": "mixed",
      "content": "A linear equation has form $ax + b = 0$ where $a \\neq 0$"
    },
    {
      "type": "math",
      "content": "x = -\\frac{b}{a}",
      "display": "block"
    }
  ],
  "quality_score": 0.95,
  "status": "published"
}
```

## 🗄️ Database Schema Visual

```
PostgreSQL Schema
═════════════════

┌─────────────────────────────────────────────────────────────┐
│                     content_items                            │
├─────────────────────────────────────────────────────────────┤
│ PK  id                    UUID                              │
│ FK  topic_id              UUID → topics(id)                 │
│     content_type          VARCHAR(50) ✓                     │
│     title                 VARCHAR(255)                       │
│     content_blocks        JSONB ← ContentRenderer format    │
│     difficulty_level      VARCHAR(20)                       │
│     quality_score         DECIMAL(3,2)                      │
│     model_used            VARCHAR(50)                       │
│     generation_tokens     INTEGER                           │
│     generation_cost       DECIMAL(10,6)                     │
│     status                VARCHAR(20)                       │
│     is_active             BOOLEAN                           │
│     created_at            TIMESTAMP                         │
│     updated_at            TIMESTAMP                         │
│     meta_data             JSONB                             │
└─────────────────────────────────────────────────────────────┘
                              │
                              │ 1:N
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    content_versions                          │
├─────────────────────────────────────────────────────────────┤
│ PK  id                    UUID                              │
│ FK  content_item_id       UUID → content_items(id)          │
│     version_number        INTEGER                           │
│     content_blocks        JSONB                             │
│     change_description    TEXT                              │
│     created_at            TIMESTAMP                         │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                  generation_requests                         │
├─────────────────────────────────────────────────────────────┤
│ PK  id                    UUID                              │
│ FK  topic_id              UUID → topics(id)                 │
│ FK  content_item_id       UUID → content_items(id)          │
│     content_type          VARCHAR(50)                       │
│     model                 VARCHAR(50)                       │
│     full_prompt           TEXT                              │
│     response_text         TEXT                              │
│     tokens_used           INTEGER                           │
│     cost                  DECIMAL(10,6)                     │
│     latency_ms            INTEGER                           │
│     status                VARCHAR(20)                       │
│     requested_at          TIMESTAMP                         │
│     completed_at          TIMESTAMP                         │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                  generation_metrics                          │
├─────────────────────────────────────────────────────────────┤
│ PK  id                    UUID                              │
│     date                  DATE                              │
│     content_type          VARCHAR(50)                       │
│     model                 VARCHAR(50)                       │
│     total_requests        INTEGER                           │
│     successful_requests   INTEGER                           │
│     total_tokens          INTEGER                           │
│     total_cost            DECIMAL(10,2)                     │
│     avg_quality_score     DECIMAL(3,2)                      │
│     avg_latency_ms        INTEGER                           │
└─────────────────────────────────────────────────────────────┘

Qdrant Collection
═════════════════

Collection: content_items
Vector Size: 1536
Distance: COSINE

Point Structure:
{
  id: "content-item-uuid",
  vector: [1536 floats],
  payload: {
    content_item_id: "uuid",
    topic_id: "uuid",
    topic_name: "Linear Equations",
    content_type: "short_notes",
    title: "Linear Equations Quick Notes",
    content_preview: "A linear equation is...",
    difficulty_level: "intermediate",
    chapter_name: "Algebra",
    subject_name: "Mathematics",
    grade_name: "Grade 10",
    status: "published",
    is_active: true
  }
}
```

## 🎨 Content Type Comparison

```
┌────────────────┬────────────┬──────────────┬────────────────┬──────────────────┐
│ Content Type   │ Length     │ Complexity   │ Use Case       │ Model (Default)  │
├────────────────┼────────────┼──────────────┼────────────────┼──────────────────┤
│ Short Notes    │ 150-300w   │ Simple       │ Quick review   │ gpt-4o-mini      │
│                │            │              │                │ (configurable)   │
├────────────────┼────────────┼──────────────┼────────────────┼──────────────────┤
│ Detailed Desc  │ 500-1000w  │ Comprehensive│ Deep learning  │ gpt-4o           │
│                │            │              │                │ (configurable)   │
├────────────────┼────────────┼──────────────┼────────────────┼──────────────────┤
│ Quick Ref      │ Minimal    │ Formula-heavy│ Formula lookup │ gpt-4o-mini      │
│                │            │              │                │ (configurable)   │
├────────────────┼────────────┼──────────────┼────────────────┼──────────────────┤
│ Q&A Pair       │ 100-200w   │ Instructional│ Practice       │ gpt-4o-mini      │
│                │            │              │                │ (configurable)   │
├────────────────┼────────────┼──────────────┼────────────────┼──────────────────┤
│ Problem        │ 200-400w   │ Step-by-step │ Problem solving│ gpt-4o           │
│                │            │              │                │ (configurable)   │
├────────────────┼────────────┼──────────────┼────────────────┼──────────────────┤
│ Flashcard      │ 50-100w    │ Memorization │ Quick recall   │ gpt-4o-mini      │
│                │            │              │                │ (configurable)   │
└────────────────┴────────────┴──────────────┴────────────────┴──────────────────┘

Models are configured via environment variables:
• OPENAI_MODEL_SHORT_NOTES, OPENAI_MODEL_DETAILED, etc.
• Or use OPENAI_DEFAULT_MODEL for all types
• Easy to change without code modifications
```

## 🔍 Search Flow

```
User Query: "Explain quadratic formula"
                │
                ▼
Generate Query Embedding
(OpenAI text-embedding-3-small)
                │
                ▼
        [1536-dim vector]
                │
                ▼
Search Qdrant Collection
WITH filters:
  - content_type IN [...]
  - difficulty_level = "..."
  - grade_id = "..."
                │
                ▼
Qdrant returns:
  - content_item_ids
  - relevance scores
  - payload data
                │
                ▼
Fetch full content from PostgreSQL
WHERE id IN (returned_ids)
AND is_active = true
                │
                ▼
Merge results with scores
Sort by relevance
                │
                ▼
Return to client:
{
  results: [
    {
      content_item_id: "...",
      title: "Quadratic Formula Explained",
      score: 0.95,
      content_blocks: [...],
      metadata: {...}
    }
  ],
  total: 45,
  has_more: true
}
```

## 💰 Cost Tracking Visual

```
Per Generation Request
═════════════════════

INPUT: Topic + Content Type + Parameters
   ↓
PROMPT RENDERING (token count)
   ↓
DETERMINE MODEL (from config)
   content_type="problem" → gpt-4o (from env)
   ↓
LLM API CALL
   ├─ Model: gpt-4o (from config)
   ├─ Prompt tokens: 800
   ├─ Completion tokens: 400
   └─ Total tokens: 1200
   ↓
COST CALCULATION
   ├─ Input cost:  $2.50/1M × 800  = $0.002
   ├─ Output cost: $10.0/1M × 400  = $0.004
   └─ Total cost:                    $0.006
   ↓
EMBEDDING GENERATION
   ├─ Embedding tokens: ~200
   └─ Cost: $0.02/1M × 200 = $0.000004
   ↓
TOTAL COST: $0.006004
   ↓
LOG TO DATABASE
   ↓
AGGREGATE IN METRICS


Daily Summary View
═════════════════

Date: 2025-10-28
┌──────────────┬──────────┬─────────┬──────────┬───────────┐
│ Content Type │ Requests │ Tokens  │ Cost     │ Avg Time  │
├──────────────┼──────────┼─────────┼──────────┼───────────┤
│ Short Notes  │ 50       │ 60,000  │ $0.90    │ 2.1s      │
│ Detailed     │ 20       │ 80,000  │ $2.40    │ 4.5s      │
│ Q&A Pair     │ 30       │ 36,000  │ $0.90    │ 1.8s      │
│ Quick Ref    │ 25       │ 30,000  │ $0.45    │ 1.5s      │
│ Problem      │ 15       │ 45,000  │ $1.35    │ 3.2s      │
│ Flashcard    │ 40       │ 20,000  │ $0.30    │ 1.2s      │
├──────────────┼──────────┼─────────┼──────────┼───────────┤
│ TOTAL        │ 180      │ 271,000 │ $6.30    │ 2.4s avg  │
└──────────────┴──────────┴─────────┴──────────┴───────────┘

Monthly Projection: $189 (at current rate)
```

## 🏗️ Docker Architecture

```
Docker Compose Stack
═══════════════════

┌─────────────────────────────────────────────────────────────┐
│                    syllabus_network                          │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌──────────────────┐  ┌──────────────────┐               │
│  │   PostgreSQL     │  │     Qdrant       │               │
│  │   (Port 5432)    │  │   (Port 6333)    │               │
│  │                  │  │                  │               │
│  │  Shared by both  │  │  Shared by both  │               │
│  │  syllabus and    │  │  syllabus and    │               │
│  │  content         │  │  content         │               │
│  └──────────────────┘  └──────────────────┘               │
│                                                              │
│  ┌──────────────────┐  ┌──────────────────┐               │
│  │  Syllabus API    │  │  Content API     │               │
│  │  (Port 8000)     │  │  (Port 8001)     │               │
│  │                  │  │                  │               │
│  │  Existing        │  │  New service     │               │
│  │  service         │  │                  │               │
│  └──────────────────┘  └──────────────────┘               │
│           ▲                      │                          │
│           └──────────────────────┘                          │
│              Content calls Syllabus                         │
│              for topic metadata                             │
│                                                              │
└─────────────────────────────────────────────────────────────┘

Volume Mounts:
├─ ../syllabus/data/postgres → PostgreSQL data (shared)
├─ ../syllabus/data/qdrant   → Qdrant storage (shared)
├─ ./server                  → Content backend code (hot reload)
└─ ./schema                  → SQL initialization scripts
```

## 📊 Metrics Dashboard Concept

```
Content Generation Dashboard
═══════════════════════════

Today's Activity                     Cost Tracking
┌──────────────────────┐            ┌──────────────────────┐
│ Generated: 180       │            │ Today:     $6.30     │
│ Success:   175 (97%) │            │ Week:      $42.10    │
│ Failed:    5   (3%)  │            │ Month:     $189.00   │
└──────────────────────┘            └──────────────────────┘

Quality Scores                       Generation Time
┌──────────────────────┐            ┌──────────────────────┐
│ Avg Score: 0.87      │            │ Avg:   2.4s          │
│ >0.8:  85%          │            │ P95:   4.8s          │
│ >0.9:  45%          │            │ P99:   7.2s          │
└──────────────────────┘            └──────────────────────┘

Content Type Distribution
┌─────────────────────────────────────────────────────────┐
│ Short Notes    ████████████████░░ 50 (28%)             │
│ Q&A Pairs      ████████░░░░░░░░░░ 30 (17%)             │
│ Flashcards     ███████████░░░░░░░ 40 (22%)             │
│ Quick Ref      ███████░░░░░░░░░░░ 25 (14%)             │
│ Detailed       █████░░░░░░░░░░░░░ 20 (11%)             │
│ Problems       ████░░░░░░░░░░░░░░ 15 (8%)              │
└─────────────────────────────────────────────────────────┘

Recent Generations
┌─────────┬──────────────────┬──────────────┬───────┬────────┐
│ Time    │ Topic            │ Type         │ Score │ Cost   │
├─────────┼──────────────────┼──────────────┼───────┼────────┤
│ 2:45 PM │ Linear Equations │ Short Notes  │ 0.92  │ $0.018 │
│ 2:43 PM │ Quadratic Form   │ Q&A Pair     │ 0.88  │ $0.025 │
│ 2:40 PM │ Derivatives      │ Detailed     │ 0.91  │ $0.082 │
│ 2:38 PM │ Trigonometry     │ Quick Ref    │ 0.85  │ $0.015 │
└─────────┴──────────────────┴──────────────┴───────┴────────┘
```

---

**This visual overview complements the detailed documentation in:**
- `context.md` - Complete technical specification
- `DEVELOPMENT_PHILOSOPHY.md` - Design principles and decisions
- `README.md` - Getting started guide
- `QUICK_START.md` - Implementation roadmap
