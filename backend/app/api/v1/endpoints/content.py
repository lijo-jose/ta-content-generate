"""
Content management endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional
import logging
import uuid
from datetime import datetime

from app.core.database import get_db
from app.core.config import settings, get_model_for_content_type
from app.schemas.content import (
    ContentResponse,
    ContentListResponse,
    GenerateContentRequest,
    GenerateContentResponse,
    ContentUpdate,
)
from app.schemas.generation import get_schema_for_content_type
from app.services.llm_service import get_llm_service
from app.services.syllabus_client import get_syllabus_client, TopicNotFoundError, SyllabusAPIError
from app.services.qdrant_service import get_qdrant_service
from app.models.content import ContentItem

logger = logging.getLogger(__name__)

router = APIRouter()


# ============================================================================
# Content Retrieval
# ============================================================================

@router.get("/{content_id}", response_model=ContentResponse)
async def get_content(
    content_id: str,
    db: Session = Depends(get_db),
):
    """
    Get a single content item by ID.
    
    Returns the content item with all its details including:
    - Content blocks (the actual generated content)
    - Metadata (model, tokens, cost, etc.)
    - Topic information
    - Status and timestamps
    """
    try:
        content_uuid = uuid.UUID(content_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid content ID format")
    
    content_item = db.query(ContentItem).filter(ContentItem.id == content_uuid).first()
    
    if not content_item:
        raise HTTPException(status_code=404, detail="Content not found")
    
    # Convert to response format
    content_blocks = content_item.content_blocks
    if isinstance(content_blocks, dict):
        content_blocks = [content_blocks]
    
    return ContentResponse(
        id=str(content_item.id),
        topic_id=str(content_item.topic_id),
        content_type=content_item.content_type,
        content_category=content_item.content_category,
        difficulty_level=content_item.difficulty_level,
        title=content_item.title,
        description=content_item.description,
        content_blocks=content_blocks,
        question_data=content_item.question_data,
        answer_data=content_item.answer_data,
        quality_score=content_item.quality_score,
        reviewed=content_item.reviewed or False,
        status=content_item.status,
        is_active=content_item.is_active,
        created_at=content_item.created_at,
        updated_at=content_item.updated_at,
        tags=[],  # TODO: Add tags support
    )


@router.get("/topic/{topic_id}", response_model=ContentListResponse)
async def get_content_by_topic(
    topic_id: str,
    content_type: Optional[str] = Query(None, description="Filter by content type"),
    difficulty_level: Optional[str] = Query(None, description="Filter by difficulty level"),
    status: Optional[str] = Query(None, description="Filter by status"),
    skip: int = Query(0, ge=0, description="Number of items to skip"),
    limit: int = Query(100, ge=1, le=100, description="Number of items to return"),
    db: Session = Depends(get_db),
):
    """
    Get all content items for a specific topic.
    
    Supports filtering by:
    - `content_type`: mcq_single, short_notes, etc.
    - `difficulty_level`: beginner, intermediate, advanced
    - `status`: draft, published, archived
    
    Returns paginated list of content items.
    """
    try:
        topic_uuid = uuid.UUID(topic_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid topic ID format")
    
    # Build query
    query = db.query(ContentItem).filter(ContentItem.topic_id == topic_uuid)
    
    # Apply filters
    if content_type:
        query = query.filter(ContentItem.content_type == content_type)
    if difficulty_level:
        query = query.filter(ContentItem.difficulty_level == difficulty_level)
    if status:
        query = query.filter(ContentItem.status == status)
    
    # Get total count
    total = query.count()
    
    # Apply pagination and ordering
    items = query.order_by(ContentItem.created_at.desc()).offset(skip).limit(limit).all()
    
    # Convert to response format
    content_items = []
    for item in items:
        content_blocks = item.content_blocks
        if isinstance(content_blocks, dict):
            content_blocks = [content_blocks]
        
        content_items.append(ContentResponse(
            id=str(item.id),
            topic_id=str(item.topic_id),
            content_type=item.content_type,
            content_category=item.content_category,
            difficulty_level=item.difficulty_level,
            title=item.title,
            description=item.description,
            content_blocks=content_blocks,
            question_data=item.question_data,
            answer_data=item.answer_data,
            quality_score=item.quality_score,
            reviewed=item.reviewed or False,
            status=item.status,
            is_active=item.is_active,
            created_at=item.created_at,
            updated_at=item.updated_at,
            tags=[],
        ))
    
    # Calculate pagination info
    page_size = limit
    total_pages = (total + page_size - 1) // page_size if page_size > 0 else 0
    current_page = (skip // page_size) + 1 if page_size > 0 else 1
    
    return ContentListResponse(
        items=content_items,
        total=total,
        page=current_page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/", response_model=ContentListResponse)
async def list_content(
    content_type: Optional[str] = Query(None, description="Filter by content type"),
    content_category: Optional[str] = Query(None, description="Filter by category"),
    difficulty_level: Optional[str] = Query(None, description="Filter by difficulty level"),
    status: Optional[str] = Query(None, description="Filter by status"),
    skip: int = Query(0, ge=0, description="Number of items to skip"),
    limit: int = Query(100, ge=1, le=100, description="Number of items to return"),
    db: Session = Depends(get_db),
):
    """
    List all content items with optional filters.
    
    Supports filtering by:
    - `content_type`: mcq_single, short_notes, problem_solving, etc.
    - `content_category`: assessment, learning, practice, reference
    - `difficulty_level`: beginner, intermediate, advanced
    - `status`: draft, published, archived
    
    Returns paginated list of content items ordered by creation date (newest first).
    """
    # Build query
    query = db.query(ContentItem)
    
    # Apply filters
    if content_type:
        query = query.filter(ContentItem.content_type == content_type)
    if content_category:
        query = query.filter(ContentItem.content_category == content_category)
    if difficulty_level:
        query = query.filter(ContentItem.difficulty_level == difficulty_level)
    if status:
        query = query.filter(ContentItem.status == status)
    
    # Get total count
    total = query.count()
    
    # Apply pagination and ordering
    items = query.order_by(ContentItem.created_at.desc()).offset(skip).limit(limit).all()
    
    # Convert to response format
    content_items = []
    for item in items:
        content_blocks = item.content_blocks
        if isinstance(content_blocks, dict):
            content_blocks = [content_blocks]
        
        content_items.append(ContentResponse(
            id=str(item.id),
            topic_id=str(item.topic_id),
            content_type=item.content_type,
            content_category=item.content_category,
            difficulty_level=item.difficulty_level,
            title=item.title,
            description=item.description,
            content_blocks=content_blocks,
            question_data=item.question_data,
            answer_data=item.answer_data,
            quality_score=item.quality_score,
            reviewed=item.reviewed or False,
            status=item.status,
            is_active=item.is_active,
            created_at=item.created_at,
            updated_at=item.updated_at,
            tags=[],
        ))
    
    # Calculate pagination info
    page_size = limit
    total_pages = (total + page_size - 1) // page_size if page_size > 0 else 0
    current_page = (skip // page_size) + 1 if page_size > 0 else 1
    
    return ContentListResponse(
        items=content_items,
        total=total,
        page=current_page,
        page_size=page_size,
        total_pages=total_pages,
    )


# ============================================================================
# Content Management
# ============================================================================

@router.put("/{content_id}", response_model=ContentResponse)
async def update_content(
    content_id: str,
    update_data: ContentUpdate,
    db: Session = Depends(get_db),
):
    """
    Update an existing content item.
    
    Allows updating:
    - Title and description
    - Content blocks, question/answer data
    - Difficulty level
    - Status
    - Tags
    
    Returns the updated content item.
    """
    try:
        content_uuid = uuid.UUID(content_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid content ID format")
    
    content_item = db.query(ContentItem).filter(ContentItem.id == content_uuid).first()
    
    if not content_item:
        raise HTTPException(status_code=404, detail="Content not found")
    
    # Update fields if provided
    if update_data.title is not None:
        content_item.title = update_data.title
    if update_data.description is not None:
        content_item.description = update_data.description
    if update_data.content_blocks is not None:
        content_item.content_blocks = update_data.content_blocks
    if update_data.question_data is not None:
        content_item.question_data = update_data.question_data
    if update_data.answer_data is not None:
        content_item.answer_data = update_data.answer_data
    if update_data.difficulty_level is not None:
        content_item.difficulty_level = update_data.difficulty_level
    if update_data.status is not None:
        content_item.status = update_data.status
    
    content_item.updated_at = datetime.utcnow()
    
    try:
        db.commit()
        db.refresh(content_item)
    except Exception as e:
        db.rollback()
        logger.error(f"Error updating content: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to update content")
    
    # Convert to response format
    content_blocks = content_item.content_blocks
    if isinstance(content_blocks, dict):
        content_blocks = [content_blocks]
    
    return ContentResponse(
        id=str(content_item.id),
        topic_id=str(content_item.topic_id),
        content_type=content_item.content_type,
        content_category=content_item.content_category,
        difficulty_level=content_item.difficulty_level,
        title=content_item.title,
        description=content_item.description,
        content_blocks=content_blocks,
        question_data=content_item.question_data,
        answer_data=content_item.answer_data,
        quality_score=content_item.quality_score,
        reviewed=content_item.reviewed or False,
        status=content_item.status,
        is_active=content_item.is_active,
        created_at=content_item.created_at,
        updated_at=content_item.updated_at,
        tags=[],
    )


@router.patch("/{content_id}/status")
async def update_content_status(
    content_id: str,
    status: str = Query(..., description="New status: draft, review, published, archived"),
    db: Session = Depends(get_db),
):
    """
    Update the status of a content item.
    
    Supported status transitions:
    - draft → review → published
    - Any status → archived
    
    Returns the updated content item.
    """
    try:
        content_uuid = uuid.UUID(content_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid content ID format")
    
    # Validate status
    valid_statuses = ["draft", "review", "published", "archived"]
    if status not in valid_statuses:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status. Must be one of: {', '.join(valid_statuses)}"
        )
    
    content_item = db.query(ContentItem).filter(ContentItem.id == content_uuid).first()
    
    if not content_item:
        raise HTTPException(status_code=404, detail="Content not found")
    
    # Update status
    content_item.status = status
    content_item.updated_at = datetime.utcnow()
    
    # If publishing, mark as reviewed
    if status == "published":
        content_item.reviewed = True
        content_item.reviewed_at = datetime.utcnow()
    
    try:
        db.commit()
        db.refresh(content_item)
    except Exception as e:
        db.rollback()
        logger.error(f"Error updating content status: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to update content status")
    
    # Convert to response format
    content_blocks = content_item.content_blocks
    if isinstance(content_blocks, dict):
        content_blocks = [content_blocks]
    
    return ContentResponse(
        id=str(content_item.id),
        topic_id=str(content_item.topic_id),
        content_type=content_item.content_type,
        content_category=content_item.content_category,
        difficulty_level=content_item.difficulty_level,
        title=content_item.title,
        description=content_item.description,
        content_blocks=content_blocks,
        question_data=content_item.question_data,
        answer_data=content_item.answer_data,
        quality_score=content_item.quality_score,
        reviewed=content_item.reviewed or False,
        status=content_item.status,
        is_active=content_item.is_active,
        created_at=content_item.created_at,
        updated_at=content_item.updated_at,
        tags=[],
    )


@router.delete("/{content_id}")
async def delete_content(
    content_id: str,
    hard_delete: bool = Query(False, description="Permanently delete (true) or soft delete (false)"),
    db: Session = Depends(get_db),
):
    """
    Delete a content item.
    
    By default, performs a soft delete (marks as inactive).
    Set `hard_delete=true` to permanently remove from database.
    
    Returns success message.
    """
    try:
        content_uuid = uuid.UUID(content_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid content ID format")
    
    content_item = db.query(ContentItem).filter(ContentItem.id == content_uuid).first()
    
    if not content_item:
        raise HTTPException(status_code=404, detail="Content not found")
    
    try:
        if hard_delete:
            # Permanent delete
            db.delete(content_item)
            message = "Content permanently deleted"
        else:
            # Soft delete
            content_item.is_active = False
            content_item.deleted_at = datetime.utcnow()
            message = "Content marked as deleted"
        
        db.commit()
        
    except Exception as e:
        db.rollback()
        logger.error(f"Error deleting content: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to delete content")
    
    return {
        "success": True,
        "message": message,
        "content_id": content_id
    }


# ============================================================================
# Content Generation
# ============================================================================

@router.post("/generate", response_model=GenerateContentResponse, status_code=201)
async def generate_content(
    request: GenerateContentRequest,
    db: Session = Depends(get_db),
):
    """
    Generate content using LLM for a specific topic.
    
    This endpoint:
    1. Fetches topic information from the Syllabus API
    2. Generates appropriate prompt based on content type
    3. Calls OpenAI with structured output schema
    4. Validates and stores the generated content
    5. Returns the created content item
    
    **Supported Content Types:**
    - `mcq_single`: Multiple choice question (single answer)
    - `short_notes`: Brief summary with key points
    - `problem_solving`: Step-by-step problem solution
    - `quick_reference`: Formula/fact card
    - `qa_pair`: Question and answer pair
    - `flashcard`: Front/back flashcard
    - `detailed_description`: Long-form content
    
    **Example Request:**
    ```json
    {
        "topic_id": "123e4567-e89b-12d3-a456-426614174000",
        "content_type": "mcq_single",
        "difficulty_level": "intermediate",
        "additional_instructions": "Focus on practical applications"
    }
    ```
    """
    logger.info(
        f"Content generation requested: topic_id={request.topic_id}, "
        f"content_type={request.content_type}"
    )
    
    try:
        # Step 1: Validate content type and get schema
        try:
            response_schema = get_schema_for_content_type(request.content_type)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
        
        logger.info(f"response schema {response_schema}")
        
        # Step 2: Fetch topic from Syllabus API
        syllabus_client = get_syllabus_client()
        try:
            topic = await syllabus_client.get_topic_by_id(request.topic_id)
        except TopicNotFoundError as e:
            raise HTTPException(status_code=404, detail=str(e))
        except SyllabusAPIError as e:
            raise HTTPException(status_code=503, detail=f"Syllabus API error: {str(e)}")
    
        logger.info(f"syllabus content {topic}")
        
        # Step 3: Generate prompt
        prompt = _build_generation_prompt(
            topic=topic,
            content_type=request.content_type,
            difficulty_level=request.difficulty_level or topic.get("difficulty_level", "intermediate"),
            additional_instructions=request.additional_instructions
        )

        logger.info(prompt)
        
        # Step 4: Call LLM service
        llm_service = get_llm_service()
        model = get_model_for_content_type(request.content_type)

        logger.info(f"model {model}")
        
        try:
            result = await llm_service.generate_content(
                prompt=prompt,
                response_schema=response_schema,
                model=model,
                temperature=0.7
            )
        except Exception as e:
            logger.error(f"LLM generation failed: {str(e)}", exc_info=True)
            raise HTTPException(
                status_code=500,
                detail=f"Content generation failed: {str(e)}"
            )
        
#        return "success"
        
        # Step 5: Store in database
        content_id = uuid.uuid4()
        content_item = ContentItem(
            id=content_id,
            topic_id=uuid.UUID(request.topic_id),
            content_category=_get_category_for_type(request.content_type),
            content_type=request.content_type,
            title=_extract_title_from_generated(result["data"], request.content_type, topic),
            description=topic.get("description", ""),
            content_blocks=result["data"] if request.content_type not in ["mcq_single", "problem_solving"] else None,
            question_data=result["data"] if request.content_type in ["mcq_single", "problem_solving"] else None,
            answer_data=None,  # Will be populated separately for security
            difficulty_level=request.difficulty_level or topic.get("difficulty_level", "intermediate"),
            estimated_time=topic.get("estimated_time_minutes"),
            model_used=result["metadata"]["model"],
            generation_tokens=result["metadata"]["total_tokens"],
            generation_cost=result["metadata"]["cost"],
            status="draft",
            is_active=True,
            tags=result["data"].get("tags", []),
            meta_data={"topic_title": topic.get("title")},
            created_at=datetime.utcnow()
        )
        
        db.add(content_item)
        db.commit()
        db.refresh(content_item)
        
        # Store in Qdrant for semantic search
        try:
            qdrant_service = get_qdrant_service()
            await qdrant_service.store_content(
                content_id=str(content_item.id),
                topic_id=str(content_item.topic_id),
                content_data={
                    "title": content_item.title,
                    "description": content_item.description,
                    "content_type": content_item.content_type,
                    "content_category": content_item.content_category,
                    "difficulty_level": content_item.difficulty_level,
                    "content_blocks": content_item.content_blocks,
                    "question_data": content_item.question_data,
                    "status": content_item.status,
                }
            )
            logger.info(f"Stored content {content_item.id} in Qdrant")
        except Exception as e:
            logger.warning(f"Failed to store content in Qdrant: {str(e)}")
            # Don't fail the request if Qdrant storage fails
        
        logger.info(
            f"Content generated successfully: content_id={content_id}, "
            f"tokens={result['metadata']['total_tokens']}, cost=${result['metadata']['cost']:.4f}"
        )
        
        # Step 6: Return response
        # Convert ORM model to dict and then to response
        # Wrap content_blocks in list if it's a dict (for learning content types)
        content_blocks = content_item.content_blocks
        if content_blocks and isinstance(content_blocks, dict):
            content_blocks = [content_blocks]
            
        content_dict = {
            "id": str(content_item.id),
            "topic_id": str(content_item.topic_id),
            "content_category": content_item.content_category,
            "content_type": content_item.content_type,
            "title": content_item.title,
            "description": content_item.description,
            "content_blocks": content_blocks,
            "question_data": content_item.question_data,
            "answer_data": content_item.answer_data,
            "difficulty_level": content_item.difficulty_level,
            "estimated_time": content_item.estimated_time,
            "quality_score": content_item.quality_score,
            "reviewed": content_item.reviewed,
            "status": content_item.status,
            "is_active": content_item.is_active,
            "created_at": content_item.created_at,
            "updated_at": content_item.updated_at,
            "created_by": content_item.created_by,
            "tags": content_item.tags or [],
        }
        
        return GenerateContentResponse(
            content_id=str(content_id),
            status="completed",
            content=ContentResponse(**content_dict),
            metadata=result["metadata"]
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error in generate_content: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")


def _build_generation_prompt(
    topic: dict,
    content_type: str,
    difficulty_level: str,
    additional_instructions: Optional[str] = None
) -> str:
    """Build the generation prompt based on topic and content type."""
    
    topic_title = topic.get("title", "")
    topic_description = topic.get("description", "")
    learning_objectives = topic.get("learning_objectives", [])
    
    # ContentRenderer format instructions (applies to all content types)
    content_renderer_guide = """
**IMPORTANT: Output Format**

You MUST return content as an array of block objects. Each block has a "type" property and content.

**Available Block Types:**

1. **heading**: `{"type": "heading", "level": 1-6, "content": "text"}`
2. **paragraph**: `{"type": "paragraph", "content": "text"}`
3. **text**: `{"type": "text", "content": "plain text"}`
4. **math**: `{"type": "math", "content": "\\\\frac{a}{b}", "display": "inline"|"block"}`
   - Use double backslash for LaTeX: \\\\frac, \\\\sqrt, \\\\sum, \\\\int
   - inline: for math within text
   - block: for displayed equations
5. **mixed**: `{"type": "mixed", "content": "Text with $\\\\frac{a}{b}$ inline math"}`
   - Use $...$ delimiters for inline math within text
6. **list**: `{"type": "list", "items": ["item1", "item2"], "ordered": true|false}`
7. **code**: `{"type": "code", "language": "python", "content": "code"}`
8. **markdown**: `{"type": "markdown", "content": "**bold** _italic_"}`

**LaTeX Math Syntax:**
- Fractions: \\\\frac{numerator}{denominator}
- Square root: \\\\sqrt{x} or \\\\sqrt[n]{x}
- Superscript: x^{2}, Subscript: x_{1}
- Greek: \\\\alpha, \\\\beta, \\\\gamma, \\\\theta, \\\\pi, \\\\sigma, \\\\Delta
- Operators: \\\\sum, \\\\int, \\\\lim, \\\\sin, \\\\cos, \\\\tan, \\\\log
- Relations: \\\\leq, \\\\geq, \\\\neq, \\\\approx, \\\\equiv
- Symbols: \\\\infty, \\\\partial, \\\\nabla, \\\\pm, \\\\times, \\\\div

**Example Output Structure:**
```json
{
  "blocks": [
    {"type": "heading", "level": 2, "content": "Topic Title"},
    {"type": "paragraph", "content": "Introduction paragraph"},
    {"type": "mixed", "content": "The formula is $E = mc^{2}$ where..."},
    {"type": "math", "content": "\\\\frac{-b \\\\pm \\\\sqrt{b^{2} - 4ac}}{2a}", "display": "block"},
    {"type": "list", "items": ["Point 1", "Point 2"], "ordered": false}
  ]
}
```
"""
    
    base_prompt = f"""{content_renderer_guide}

Generate educational content for the following topic:

**Topic:** {topic_title}
**Description:** {topic_description}
**Difficulty Level:** {difficulty_level}

**Learning Objectives:**
{chr(10).join(f"- {obj}" for obj in learning_objectives) if learning_objectives else "N/A"}

**Content Type:** {content_type}
"""
    
    if additional_instructions:
        base_prompt += f"\n**Additional Instructions:** {additional_instructions}\n"
    
    # Add content-type specific instructions
    if content_type == "mcq_single":
        base_prompt += """
**MCQ Structure (using ContentRenderer blocks):**
1. Start with a heading block for the question
2. Use paragraph/mixed blocks for question context
3. Use a list block (ordered=true) for options (A, B, C, D)
4. Add a heading "Explanation" (level 3)
5. Use paragraph/mixed/math blocks to explain the correct answer
6. Add a heading "Hint" (level 3) if helpful
7. Use paragraph blocks for the hint

**Requirements:**
- Exactly 4 options (A, B, C, D)
- Make distractors plausible but clearly incorrect
- Provide clear explanation with reasoning
- Use math blocks for mathematical expressions
- Use mixed blocks for inline math within sentences

**Example:**
```json
{
  "blocks": [
    {"type": "heading", "level": 2, "content": "Question"},
    {"type": "mixed", "content": "What is the derivative of $f(x) = x^{2}$ with respect to $x$?"},
    {"type": "list", "items": ["A) $x$", "B) $2x$", "C) $x^{2}$", "D) $2$"], "ordered": true},
    {"type": "heading", "level": 3, "content": "Explanation"},
    {"type": "mixed", "content": "Using the power rule $\\\\frac{d}{dx}x^{n} = nx^{n-1}$, we get:"},
    {"type": "math", "content": "\\\\frac{d}{dx}x^{2} = 2x^{2-1} = 2x", "display": "block"},
    {"type": "paragraph", "content": "Therefore, the correct answer is B) 2x."}
  ]
}
```
"""
    elif content_type == "short_notes":
        base_prompt += """
**Short Notes Structure (using ContentRenderer blocks):**
1. Start with a heading block for the title
2. Add a paragraph block for summary/overview
3. Use heading (level 3) for "Key Points"
4. Use list blocks for key concepts
5. Add heading "Examples" if applicable
6. Use paragraph/mixed/math blocks for examples
7. End with "Remember" section using paragraph blocks

**Requirements:**
- 3-7 key points
- Concise and focused
- Use mixed blocks for text with inline math
- Use math blocks (display=block) for important formulas
- Add practical examples where helpful

**Example:**
```json
{
  "blocks": [
    {"type": "heading", "level": 2, "content": "Quadratic Formula"},
    {"type": "paragraph", "content": "The quadratic formula solves equations of the form ax² + bx + c = 0."},
    {"type": "heading", "level": 3, "content": "Formula"},
    {"type": "math", "content": "x = \\\\frac{-b \\\\pm \\\\sqrt{b^{2} - 4ac}}{2a}", "display": "block"},
    {"type": "heading", "level": 3, "content": "Key Points"},
    {"type": "list", "items": ["Works for any quadratic equation", "± gives two solutions", "Discriminant b²-4ac determines solution types"], "ordered": false}
  ]
}
```
"""
    elif content_type == "problem_solving":
        base_prompt += """
**Problem Solving Structure (using ContentRenderer blocks):**
1. Heading "Problem" (level 2)
2. Paragraph/mixed blocks for problem statement
3. Heading "Given" (level 3) with list of given data
4. Heading "Solution" (level 3)
5. Step-by-step solution using:
   - Heading (level 4) for each step: "Step 1: Description"
   - Paragraph/mixed blocks for explanation
   - Math blocks (display=block) for key equations
6. Heading "Answer" (level 3)
7. Paragraph/mixed block for final answer

**Requirements:**
- Clear problem statement
- List all given information
- Show detailed step-by-step reasoning
- Use math blocks for calculations
- Highlight key concepts used
- Provide final answer clearly

**Example:**
```json
{
  "blocks": [
    {"type": "heading", "level": 2, "content": "Problem"},
    {"type": "mixed", "content": "Find the area of a circle with radius $r = 5$ cm."},
    {"type": "heading", "level": 3, "content": "Given"},
    {"type": "list", "items": ["Radius r = 5 cm", "Formula: A = πr²"], "ordered": false},
    {"type": "heading", "level": 3, "content": "Solution"},
    {"type": "heading", "level": 4, "content": "Step 1: Apply the formula"},
    {"type": "math", "content": "A = \\\\pi r^{2} = \\\\pi (5)^{2}", "display": "block"},
    {"type": "heading", "level": 4, "content": "Step 2: Calculate"},
    {"type": "math", "content": "A = 25\\\\pi \\\\approx 78.54 \\\\text{ cm}^{2}", "display": "block"},
    {"type": "heading", "level": 3, "content": "Answer"},
    {"type": "mixed", "content": "The area is $25\\\\pi$ cm² or approximately 78.54 cm²."}
  ]
}
```
"""
    elif content_type == "quick_reference":
        base_prompt += """
**Quick Reference Structure (using ContentRenderer blocks):**
1. Heading for title (level 2)
2. Paragraph for brief description
3. Heading "Formula/Concept" (level 3)
4. Math blocks for formulas (display=block)
5. Heading "When to Use" (level 3)
6. List of use cases
7. Heading "Example" (level 3)
8. Paragraph/mixed/math blocks for example

**Requirements:**
- Concise and scannable
- Clear formula presentation
- Practical use cases
- Quick example
- Use math blocks for formulas
"""
    elif content_type == "qa_pair":
        base_prompt += """
**Q&A Pair Structure (using ContentRenderer blocks):**
1. Heading "Question" (level 2)
2. Paragraph/mixed blocks for question
3. Heading "Answer" (level 2)
4. Paragraph/mixed/math blocks for answer
5. Heading "Explanation" (level 3) if needed
6. Additional paragraph/mixed/math blocks for details

**Requirements:**
- Clear, specific question
- Comprehensive answer
- Use mixed blocks for inline math
- Use math blocks for displayed equations
- Provide context and reasoning
"""
    elif content_type == "flashcard":
        base_prompt += """
**Flashcard Structure (using ContentRenderer blocks):**
1. Heading "Front" (level 2)
2. Paragraph/mixed blocks for question/term
3. Heading "Back" (level 2)
4. Paragraph/mixed/math blocks for answer/definition
5. Heading "Hint" (level 3) if helpful
6. Paragraph blocks for hint

**Requirements:**
- Front: Concise question or term
- Back: Clear answer or definition
- Use mixed blocks for inline math
- Optional hint for complex concepts
- Keep it focused and memorable
"""
    elif content_type == "detailed_description":
        base_prompt += """
**Detailed Description Structure (using ContentRenderer blocks):**
1. Main heading for title (level 1)
2. Heading "Introduction" (level 2)
3. Paragraph blocks for introduction
4. Multiple sections, each with:
   - Heading for section title (level 2)
   - Paragraph/mixed/math blocks for content
   - List blocks for key points
   - Math blocks for formulas
5. Heading "Conclusion" (level 2)
6. Paragraph blocks for conclusion
7. Heading "Key Takeaways" (level 2)
8. List of takeaways

**Requirements:**
- Comprehensive coverage of topic
- Well-organized sections (2-5 sections)
- Use mixed blocks for inline math
- Use math blocks for important formulas
- 3-7 key takeaways
- Clear, educational tone
"""
    
    return base_prompt


def _get_category_for_type(content_type: str) -> str:
    """Map content type to category."""
    assessment_types = ["mcq_single", "problem_solving"]
    learning_types = ["short_notes", "detailed_description"]
    reference_types = ["quick_reference", "qa_pair", "flashcard"]
    
    if content_type in assessment_types:
        return "assessment"
    elif content_type in learning_types:
        return "learning"
    elif content_type in reference_types:
        return "reference"
    else:
        return "composite"


def _extract_title_from_generated(data: dict, content_type: str, topic: dict) -> str:
    """Extract a suitable title from generated content."""
    if "title" in data:
        return data["title"]
    elif "question" in data:
        return data["question"][:100] + ("..." if len(data.get("question", "")) > 100 else "")
    else:
        return f"{topic.get('title', 'Content')} - {content_type}"


@router.get("", response_model=ContentListResponse)
async def list_content(
    skip: int = Query(0, ge=0, description="Number of items to skip"),
    limit: int = Query(20, ge=1, le=100, description="Number of items to return"),
    search: Optional[str] = Query(None, description="Search query"),
    content_type: Optional[str] = Query(None, description="Filter by content type"),
    topic_id: Optional[str] = Query(None, description="Filter by topic ID"),
    status: Optional[str] = Query(None, description="Filter by status"),
    db: Session = Depends(get_db),
):
    """
    List all content items with optional filtering and pagination.
    """
    # TODO: Implement actual database query
    # For now, return empty list
    return {
        "items": [],
        "total": 0,
        "page": skip // limit + 1,
        "page_size": limit,
        "total_pages": 0,
    }


@router.get("/{content_id}", response_model=ContentResponse)
async def get_content(
    content_id: str,
    include_answer: bool = Query(False, description="Include answer data (requires permissions)"),
    db: Session = Depends(get_db),
):
    """
    Get a specific content item by ID.
    
    - **content_id**: UUID of the content item
    - **include_answer**: Whether to include answer data (for teachers/after submission)
    """
    # TODO: Implement actual database query
    raise HTTPException(status_code=404, detail="Content not found")


@router.post("", response_model=ContentResponse, status_code=201)
async def create_content(
    # content: ContentCreate,
    db: Session = Depends(get_db),
):
    """
    Create a new content item manually.
    
    Note: For LLM generation, use the /generation endpoints instead.
    """
    # TODO: Implement content creation
    raise HTTPException(status_code=501, detail="Not implemented yet")


@router.put("/{content_id}", response_model=ContentResponse)
async def update_content(
    content_id: str,
    # content: ContentUpdate,
    db: Session = Depends(get_db),
):
    """
    Update an existing content item.
    """
    # TODO: Implement content update
    raise HTTPException(status_code=501, detail="Not implemented yet")


@router.delete("/{content_id}")
async def delete_content(
    content_id: str,
    db: Session = Depends(get_db),
):
    """
    Delete (soft delete) a content item.
    """
    # TODO: Implement content deletion
    raise HTTPException(status_code=501, detail="Not implemented yet")


# ============================================================================
# Semantic Search
# ============================================================================

@router.get("/search/similar")
async def search_similar_content(
    query: Optional[str] = Query(None, description="Search query text"),
    content_id: Optional[str] = Query(None, description="Find similar to this content ID"),
    content_type: Optional[str] = Query(None, description="Filter by content type"),
    difficulty_level: Optional[str] = Query(None, description="Filter by difficulty"),
    limit: int = Query(10, ge=1, le=50, description="Maximum number of results"),
):
    """
    Search for similar content using semantic search.
    
    Provide either:
    - `query`: Text to search for (will find semantically similar content)
    - `content_id`: Find content similar to this item
    
    Optional filters:
    - `content_type`: mcq_single, short_notes, etc.
    - `difficulty_level`: beginner, intermediate, advanced
    
    Returns list of similar content items with similarity scores.
    """
    if not query and not content_id:
        raise HTTPException(
            status_code=400,
            detail="Either 'query' or 'content_id' must be provided"
        )
    
    try:
        qdrant_service = get_qdrant_service()
        
        # Prepare filters
        filters = {}
        if content_type:
            filters["content_type"] = content_type
        if difficulty_level:
            filters["difficulty_level"] = difficulty_level
        
        # Search
        results = await qdrant_service.search_similar_content(
            query_text=query,
            content_id=content_id,
            limit=limit,
            filters=filters if filters else None
        )
        
        return {
            "query": query,
            "content_id": content_id,
            "results": results,
            "total": len(results)
        }
        
    except Exception as e:
        logger.error(f"Search failed: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Search failed: {str(e)}"
        )
