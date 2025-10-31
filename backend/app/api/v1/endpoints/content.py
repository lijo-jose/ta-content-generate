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
)
from app.schemas.generation import get_schema_for_content_type
from app.services.llm_service import get_llm_service
from app.services.syllabus_client import get_syllabus_client, TopicNotFoundError, SyllabusAPIError
from app.models.content import ContentItem

logger = logging.getLogger(__name__)

router = APIRouter()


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
        
        # Step 2: Fetch topic from Syllabus API
        syllabus_client = get_syllabus_client()
        try:
            topic = await syllabus_client.get_topic_by_id(request.topic_id)
        except TopicNotFoundError as e:
            raise HTTPException(status_code=404, detail=str(e))
        except SyllabusAPIError as e:
            raise HTTPException(status_code=503, detail=f"Syllabus API error: {str(e)}")
        
        # Step 3: Generate prompt
        prompt = _build_generation_prompt(
            topic=topic,
            content_type=request.content_type,
            difficulty_level=request.difficulty_level or topic.get("difficulty_level", "intermediate"),
            additional_instructions=request.additional_instructions
        )
        
        # Step 4: Call LLM service
        llm_service = get_llm_service()
        model = get_model_for_content_type(request.content_type)
        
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
    
    base_prompt = f"""Generate educational content for the following topic:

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
Create a high-quality multiple-choice question with exactly 4 options.
- Ensure the question tests understanding, not just memorization
- Make distractors plausible but clearly incorrect
- Provide a clear explanation of why the correct answer is right
- Use proper formatting for any mathematical notation
"""
    elif content_type == "short_notes":
        base_prompt += """
Create concise, focused notes that capture the essential concepts.
- Include 3-7 key points
- Add practical examples where helpful
- Include memory aids if applicable
- Use clear, concise language
"""
    elif content_type == "problem_solving":
        base_prompt += """
Create a problem that applies the concepts from this topic.
- Provide clear given information
- Show step-by-step solution process
- Explain the reasoning at each step
- Highlight key concepts used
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
