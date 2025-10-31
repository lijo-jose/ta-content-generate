# Content Generation Frontend

A Next.js 16 application for generating and managing educational content using AI.

## Features

- **Content Generation**: Generate various types of educational content (MCQs, notes, problems, flashcards, etc.)
- **Content Browser**: Browse, filter, and search through generated content
- **Content Viewer**: View and edit individual content items with type-specific rendering
- **Status Management**: Manage content workflow (draft → review → published → archived)

## Tech Stack

- **Framework**: Next.js 16.0.1 with React 19.2.0
- **Language**: TypeScript 5
- **Styling**: CSS Modules
- **API Client**: Custom TypeScript client (`/lib/contentApi.ts`)

## Setup

1. Install dependencies:
```bash
npm install
```

2. Configure environment variables:
Create a `.env.local` file:
```bash
NEXT_PUBLIC_CONTENT_API_URL=http://localhost:8001/api/v1
```

3. Start the development server:
```bash
npm run dev
```

4. Open [http://localhost:3000](http://localhost:3000)

## Project Structure

```
frontend/
├── app/
│   ├── page.tsx              # Main application page with navigation
│   ├── page.module.css       # Page-level styles
│   ├── layout.tsx            # Root layout
│   └── globals.css           # Global styles
├── components/
│   ├── ContentGenerator.tsx  # Content generation form
│   ├── ContentGenerator.module.css
│   ├── ContentBrowser.tsx    # Content list with filters
│   ├── ContentBrowser.module.css
│   ├── ContentViewer.tsx     # Content display and editing
│   └── ContentViewer.module.css
└── lib/
    └── contentApi.ts         # API client for backend
```

## Components

### ContentGenerator
Generate new educational content for topics.

**Props:**
- `topicId` (required): ID of the topic to generate content for
- `topicTitle` (optional): Display name of the topic
- `onContentGenerated` (optional): Callback after successful generation

**Features:**
- Select content type (MCQ, notes, problems, etc.)
- Choose difficulty level (beginner to expert)
- Add custom instructions
- View generation metadata (tokens, cost, model)

### ContentBrowser
Browse and filter generated content.

**Props:**
- `topicId` (optional): Filter content by topic
- `onContentSelect` (optional): Callback when content is clicked

**Features:**
- Filter by type, difficulty, and status
- Pagination (20 items per page)
- Status badges (draft, review, published, archived)
- Click to view individual items

### ContentViewer
View and manage individual content items.

**Props:**
- `content` (required): ContentItem to display
- `onUpdate` (optional): Callback after content update
- `onDelete` (optional): Callback after content deletion
- `onClose` (optional): Callback to close viewer

**Features:**
- Type-specific content rendering:
  - MCQ: Question with options, correct answer highlighted
  - Short Notes: Structured sections with points
  - Problem Solving: Step-by-step solutions
  - Quick Reference: Definitions with examples
  - Q&A Pairs: Question and answer format
  - Flashcards: Front/back card display
  - Detailed Description: Rich content blocks
- Edit title and description
- Change status (draft/review/published/archived)
- Delete content (soft delete)
- View metadata (ID, quality score, dates)

## API Client

The `contentApi` singleton provides methods for:

- `generateContent(request)` - Generate new content
- `getContent(id)` - Retrieve single content item
- `listContent(filters)` - List all content with filters
- `getContentByTopic(topicId, filters)` - Get topic's content
- `updateContent(id, updates)` - Update content fields
- `updateContentStatus(id, status)` - Change content status
- `deleteContent(id, hardDelete?)` - Delete content
- `searchSimilar(params)` - Semantic search
- `health()` - Check backend health

## Content Types

1. **MCQ Single Answer** - Multiple choice questions with one correct answer
2. **Short Notes** - Concise notes organized in sections
3. **Problem Solving** - Step-by-step problem solutions
4. **Quick Reference** - Definitions and key concepts
5. **Q&A Pair** - Question and answer format
6. **Flashcard** - Front/back study cards
7. **Detailed Description** - Comprehensive content blocks

## Status Workflow

- **Draft** → Initial state, editable
- **Review** → Ready for review
- **Published** → Approved and live
- **Archived** → Removed from active use

## Development

Build for production:
```bash
npm run build
```

Start production server:
```bash
npm start
```

Lint code:
```bash
npm run lint
```

## Backend Requirements

This frontend requires the Content Generation Backend API running at the configured URL (default: `http://localhost:8001/api/v1`).

Required backend endpoints:
- `POST /content/generate` - Generate content
- `GET /content/{id}` - Get content by ID
- `GET /content/` - List all content
- `GET /content/topic/{topic_id}` - Get topic content
- `PUT /content/{id}` - Update content
- `PATCH /content/{id}/status` - Update status
- `DELETE /content/{id}` - Delete content
- `GET /content/search/similar` - Semantic search

See the backend README for setup instructions.
