# Educational Content Generation System

A microservice for generating educational content (short notes, Q&A, problems, detailed descriptions, quick references) using LLM. Integrates with the Syllabus system and shares infrastructure (PostgreSQL & Qdrant).

## 🎯 Purpose

Generate various types of educational content for syllabus topics using GPT-4/GPT-4o that can be directly rendered by the ContentRenderer component.

## � Quick Start

### One-Command Setup

```bash
# Complete automated setup
./scripts/setup-all.sh
```

This will:
- ✅ Start all services (Postgres, Qdrant, Syllabus, Content)
- ✅ Initialize content_db database
- ✅ Run migrations
- ✅ Verify everything is working

**Prerequisites:**
- Docker & Docker Compose installed
- OpenAI API key in `.env` file

### Manual Setup

```bash
# 1. Create environment file
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY

# 2. Start services
docker-compose up -d

# 3. Initialize database
./scripts/init-content-db.sh

# 4. Run migrations
./scripts/run-migrations.sh
```

### Access the Services

Once all services are running:

- **Content Generator UI**: http://localhost:3001
  - Generate and manage educational content
  - Browse with filters (type, difficulty, status)
  - View and edit content items
  
- **Content API**: http://localhost:8001/api/v1
  - API documentation: http://localhost:8001/docs
  - Health check: http://localhost:8001/health
  
- **Syllabus UI**: http://localhost:3000
  - Main syllabus management interface
  
- **Syllabus API**: http://localhost:8000
  - API documentation: http://localhost:8000/docs

- **Qdrant Dashboard**: http://localhost:6333/dashboard
  - Vector database management

See [scripts/README.md](./scripts/README.md) for detailed documentation.

## �📋 Project Status

**Current Phase:** Phase 1 - Foundation ✅ **COMPLETE**  
**Started:** October 28, 2025  
**Last Updated:** October 31, 2025

### Completed ✅
- ✅ Backend project structure
- ✅ FastAPI application with health checks
- ✅ Database models (4 tables for content management)
- ✅ Docker Compose setup (integrated with Syllabus)
- ✅ Alembic migrations framework
- ✅ Shared infrastructure (PostgreSQL & Qdrant)
- ✅ Setup automation scripts
- ✅ Content generation with OpenAI Responses API
- ✅ All 7 content types implemented
- ✅ Content retrieval endpoints (GET by ID, topic, list)
- ✅ Content management endpoints (PUT, PATCH, DELETE)
- ✅ Qdrant vector storage with semantic search
- ✅ Frontend UI with React/Next.js
- ✅ Content Generator, Browser, and Viewer components

### In Progress 🚧
- ⏳ Testing all content types end-to-end
- ⏳ Batch content generation
- ⏳ Advanced quality scoring

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│               Shared Infrastructure                     │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  ┌────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │  Syllabus  │  │   Content    │  │   Content    │  │
│  │    UI      │  │   Generator  │  │   Backend    │  │
│  │  :3000     │  │      UI      │  │    :8001     │  │
│  └─────┬──────┘  │   :3001      │  └──────┬───────┘  │
│        │         └──────┬───────┘         │           │
│        │                │                 │           │
│        ▼                ▼                 ▼           │
│  ┌──────────┐         HTTP API      ┌──────────┐    │
│  │ Syllabus │◄───────────────────────┤ Content  │    │
│  │  :8000   │                        │  :8001   │    │
│  └────┬─────┘                        └────┬─────┘    │
│       │                                   │           │
│       ▼                                   ▼           │
│  ┌─────────────────┐              ┌─────────────┐   │
│  │   PostgreSQL    │              │   Qdrant    │   │
│  │   :5432         │              │   :6333     │   │
│  │ • syllabus      │              │ • syllabus  │   │
│  │ • content_db    │              │ • content   │   │
│  └─────────────────┘              └─────────────┘   │
└─────────────────────────────────────────────────────────┘
```

### Services
- **Syllabus UI** (Port 3000) - Main syllabus management interface
- **Content Generator UI** (Port 3001) - Content generation and management interface
- **Syllabus Backend** (Port 8000) - Syllabus API
- **Content Backend** (Port 8001) - Content generation API
- **PostgreSQL** (Port 5432) - Shared database with 2 databases
- **Qdrant** (Port 6333) - Vector database for semantic search

### Content Types
1. **Short Notes** - Concise summaries (150-300 words)
2. **Detailed Description** - Comprehensive explanations (500-1000 words)
3. **Quick Reference** - Formula cards and key facts
4. **Q&A Pairs** - Questions with step-by-step solutions
5. **Problems** - Practice problems with detailed solutions
6. **Flashcards** - Quick memorization cards

### Key Features
- ✅ **LLM-Powered Generation** - Uses OpenAI GPT-4/4o
- ✅ **Format Validation** - Ensures ContentRenderer compatibility
- ✅ **Semantic Search** - Find content by meaning using Qdrant
- ✅ **Quality Scoring** - Automated quality metrics
- ✅ **Cost Tracking** - Monitor OpenAI API usage and costs
- ✅ **Version History** - Track content evolution
- ✅ **Independent Testing** - Can run standalone without full syllabus

## ⚡ Quick Start

### Prerequisites
- Docker and Docker Compose
- OpenAI API key

### Option 1: All-in-One Setup (Recommended for Development)

Run **both** syllabus and content services from this repository:

```bash
cd /Users/lijojose/work/tulio-academy/content

# Setup
cp .env.example .env
# Add your OpenAI API key
echo "OPENAI_API_KEY=your-key-here" >> .env

# Start all services (postgres, qdrant, syllabus-api, content-api)
docker-compose up -d

# Initialize databases
./scripts/init-databases.sh

# Run migrations
docker exec -it content-api alembic upgrade head
```

See [DOCKER_SETUP.md](./DOCKER_SETUP.md) for complete all-in-one setup guide.

### Option 2: Separate Services (Production-like)

Run syllabus and content as separate services:

```bash
# Terminal 1 - Start syllabus (provides postgres & qdrant)
cd /Users/lijojose/work/tulio-academy/syllabus
docker-compose up -d

# Terminal 2 - Start content
cd /Users/lijojose/work/tulio-academy/content
./scripts/setup.sh
```

See [SHARED_INFRASTRUCTURE.md](./SHARED_INFRASTRUCTURE.md) for shared infrastructure details.

## 📖 Documentation

### Essential Reading (Start Here!)
1. **[IMPLEMENTATION_PLAN.md](./IMPLEMENTATION_PLAN.md)** - 🆕 Complete implementation plan with frontend specs, pages, and deployment (START HERE!)
2. **[MODULAR_ARCHITECTURE.md](./MODULAR_ARCHITECTURE.md)** - 🆕 Microservices design with syllabus integration
3. **[EXTENSIBLE_CONTENT_DESIGN.md](./EXTENSIBLE_CONTENT_DESIGN.md)** - 🆕 Question types, assessment system, and extensibility
4. **[context.md](./context.md)** - Original detailed technical plan and architecture
5. **[DEVELOPMENT_PHILOSOPHY.md](./DEVELOPMENT_PHILOSOPHY.md)** - Development approach and principles

### Quick References
- **[QUICK_START.md](./QUICK_START.md)** - Getting started guide
- **[OPENAI_INTEGRATION.md](./OPENAI_INTEGRATION.md)** - 🆕 OpenAI Structured Outputs integration
- **[MODEL_CONFIG_UPDATE.md](./MODEL_CONFIG_UPDATE.md)** - OpenAI model configuration
- **[VISUAL_OVERVIEW.md](./VISUAL_OVERVIEW.md)** - Visual architecture diagrams

### Related Documentation
- **Syllabus System**: `../syllabus/README.md`
- **Content Format Spec**: `../content-vioew/LLM_CONTENT_GENERATION_GUIDE.md`
- **ContentRenderer**: `../content-vioew/README.md`

## 🗂️ Project Structure

```
content/
├── README.md                      # This file
├── context.md                     # Complete project plan ⭐
├── DEVELOPMENT_PHILOSOPHY.md      # Development principles
├── docker-compose.yml             # Docker services
├── .env.example                   # Environment template
│
├── schema/                        # Database schema
│   ├── 01_content_tables.sql     # Content tables
│   └── 02_seed_content.sql       # Sample data
│
├── server/                        # FastAPI backend
│   ├── app/
│   │   ├── api/                  # API endpoints
│   │   ├── services/             # Business logic
│   │   ├── models/               # SQLAlchemy models
│   │   ├── schemas/              # Pydantic schemas
│   │   ├── prompts/              # LLM prompt templates
│   │   └── utils/                # Utilities
│   ├── tests/                    # Test suite
│   ├── requirements.txt          # Python dependencies
│   └── Dockerfile
│
└── docs/                         # Additional documentation
```

## 🔌 Integration with Syllabus

### Database
- **Shared PostgreSQL**: Extends syllabus database with new tables
- **Shared Qdrant**: New collection `content_items` (separate from `syllabus_topics`)

### Docker
- Extends syllabus docker-compose.yml
- Uses same network and volumes
- Independent service on port 8001

### API
- Content generation service calls syllabus API for topic metadata
- Can be accessed independently or integrated

## 📊 API Endpoints

### Content Generation
```
POST   /api/v1/content/generate          # Generate single content
POST   /api/v1/content/batch-generate    # Batch generation
GET    /api/v1/content/{id}              # Get content
GET    /api/v1/topics/{topic_id}/content # All content for topic
```

### Search
```
POST   /api/v1/content/search            # Semantic search
```

### Metrics
```
GET    /api/v1/metrics/generation        # Generation stats
GET    /api/v1/metrics/costs             # Cost tracking
GET    /api/v1/metrics/quality           # Quality metrics
```

## 🎨 Content Format

All generated content follows the ContentRenderer format - a JavaScript array of content block objects.

**Example:**
```json
[
  {
    "type": "heading",
    "level": 2,
    "content": "Pythagorean Theorem"
  },
  {
    "type": "mixed",
    "content": "In a right triangle: $a^2 + b^2 = c^2$"
  },
  {
    "type": "math",
    "content": "c = \\sqrt{a^2 + b^2}",
    "display": "block"
  }
]
```

**Supported Block Types:**
- `heading`, `paragraph`, `text`, `mixed`
- `math` (LaTeX), `markdown`
- `list`, `code`, `html`, `svg`
- `columns`, `grid` (layouts)

See `../content-vioew/LLM_CONTENT_GENERATION_GUIDE.md` for complete specification.

## 🧪 Testing

### Run Tests
```bash
# Unit tests
docker-compose exec content-backend pytest tests/unit

# Integration tests
docker-compose exec content-backend pytest tests/integration

# All tests with coverage
docker-compose exec content-backend pytest --cov=app tests/
```

### Test Data
The system includes seed data for testing without full syllabus:
- Sample topics across Math, Physics, Chemistry
- Multiple grades and difficulty levels
- Various content complexity

## 📈 Monitoring

### Cost Tracking
Every generation request is logged with:
- Model used
- Tokens consumed
- Cost in USD
- Generation time

### Quality Metrics
- Format validation score
- Content quality score (automated)
- Manual review status
- Version history

### View Metrics
```bash
# Generation summary
curl http://localhost:8001/api/v1/metrics/generation

# Cost breakdown
curl http://localhost:8001/api/v1/metrics/costs

# Quality trends
curl http://localhost:8001/api/v1/metrics/quality
```

## 🛠️ Development

### Tech Stack
- **Python 3.13** - Latest stable
- **FastAPI** - Web framework
- **PostgreSQL 17** - Database (shared with syllabus)
- **Qdrant** - Vector search (shared service, new collection)
- **SQLAlchemy 2.0** - ORM
- **Pydantic v2** - Validation
- **OpenAI API** - LLM for generation (configurable models via .env)

### Model Configuration

The system uses environment variables to configure which OpenAI models to use:

```bash
# Per content type (recommended for cost optimization)
OPENAI_MODEL_SHORT_NOTES=gpt-4o-mini      # Simple content
OPENAI_MODEL_DETAILED=gpt-4o              # Complex content
OPENAI_MODEL_QUICK_REF=gpt-4o-mini
OPENAI_MODEL_QA=gpt-4o-mini
OPENAI_MODEL_PROBLEM=gpt-4o
OPENAI_MODEL_FLASHCARD=gpt-4o-mini

# Or use single model for all types
OPENAI_DEFAULT_MODEL=gpt-4o-mini
```

**Benefits:**
- Switch models without code changes
- Optimize costs per content type
- Test with different models easily
- Future-proof (gpt-5, claude, etc.)

### Development Workflow
1. Make code changes in `server/app/`
2. Changes auto-reload (Docker volume mount)
3. Test with API calls
4. Validate format with ContentRenderer
5. Check metrics and costs

### Add New Content Type
1. Create prompt template in `server/app/prompts/`
2. Add to `content_type` enum in schema
3. Update generation service
4. Add validation rules
5. Test and iterate

## 🎓 Development Philosophy

This project follows the same principles as the syllabus system:

1. **Question Everything** - Why this format? Why this database structure?
2. **Embrace Constraints** - OpenAI costs → track everything
3. **Iterate Rapidly** - Build one content type at a time
4. **Simplicity** - Use ContentRenderer format as-is, no custom formats
5. **Learn from Failures** - Log everything, iterate on prompts

See `DEVELOPMENT_PHILOSOPHY.md` for detailed philosophy.

## 🚦 Development Roadmap

### Phase 1: Foundation (Week 1-2)
- [ ] Project structure and Docker setup
- [ ] Database schema and migrations
- [ ] Basic CRUD operations
- [ ] Qdrant collection setup

### Phase 2: LLM Integration (Week 2-3)
- [ ] Prompt templates for each content type
- [ ] Generation service implementation
- [ ] Content validation pipeline
- [ ] API endpoints

### Phase 3: Quality & Search (Week 3-4)
- [ ] Quality scoring system
- [ ] Semantic search
- [ ] Filtering and pagination
- [ ] Review workflow

### Phase 4: Optimization (Week 4-5)
- [ ] Metrics and monitoring
- [ ] Cost optimization
- [ ] Performance tuning
- [ ] Prompt refinement

### Phase 5: Testing & Docs (Week 5-6)
- [ ] Comprehensive testing
- [ ] API documentation
- [ ] Integration guides
- [ ] Deployment guides

## 💡 Key Decisions

### Why Extend Syllabus Database?
- Simpler than separate database
- Maintains referential integrity
- Shared Docker setup

### Why Separate Qdrant Collection?
- Different search use case
- Different payload structure
- Easier to optimize independently

### Why Store ContentRenderer Format?
- No transformation needed at display time
- Validates format early
- Easier debugging

### Why Track Every Generation?
- Cost accountability
- Prompt optimization
- Quality improvement
- Usage analytics

## 🔒 Security

- **No Authentication** - Auth-agnostic (handled by parent app)
- **Input Validation** - Pydantic schemas
- **HTML Sanitization** - DOMPurify for html blocks
- **Rate Limiting** - Prevent API abuse
- **Cost Limits** - Configurable spending caps
- **Secure Secrets** - Environment variables only

## 🤝 Contributing

### Before Starting
1. Read `context.md` completely
2. Understand ContentRenderer format spec
3. Review syllabus system architecture
4. Familiarize with development philosophy

### Development Process
1. Create feature branch
2. Follow existing code structure
3. Add tests for new features
4. Update documentation
5. Test with ContentRenderer
6. Check costs and metrics

## 📞 Support

### Issues?
1. Check logs: `docker-compose logs content-backend`
2. Verify environment variables
3. Test database connection
4. Check OpenAI API key
5. Review error responses

### Common Issues
- **Generation fails**: Check OpenAI API key and quota
- **Format validation errors**: Review LLM_CONTENT_GENERATION_GUIDE.md
- **Database connection**: Ensure syllabus PostgreSQL is running
- **Qdrant errors**: Check collection exists and is configured

## 📚 Resources

### Internal
- [Syllabus System](../syllabus/README.md)
- [ContentRenderer Component](../content-vioew/README.md)
- [Content Format Guide](../content-vioew/LLM_CONTENT_GENERATION_GUIDE.md)
- [Grid Layout Guide](../content-vioew/GRID_LAYOUT_GUIDE.md)

### External
- [OpenAI API Documentation](https://platform.openai.com/docs)
- [Qdrant Documentation](https://qdrant.tech/documentation/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)

## 📄 License

[To be determined]

---

**Ready to start?** Read `context.md` for the complete technical plan, then begin with Phase 1!

**Questions?** Review the development philosophy and architectural decisions in `context.md`.

**Need help?** Check the syllabus system implementation as a reference.
