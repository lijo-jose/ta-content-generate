"""
Pydantic schemas for Content API requests and responses
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


class ContentCategory(str, Enum):
    """Content category enum"""
    LEARNING = "learning"
    ASSESSMENT = "assessment"
    REFERENCE = "reference"
    COMPOSITE = "composite"


class DifficultyLevel(str, Enum):
    """Difficulty level enum"""
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    EXPERT = "expert"


class ContentStatus(str, Enum):
    """Content status enum"""
    DRAFT = "draft"
    REVIEW = "review"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class ContentBase(BaseModel):
    """Base schema for content"""
    title: str = Field(..., description="Content title")
    description: Optional[str] = Field(None, description="Content description")
    content_category: ContentCategory
    content_type: str = Field(..., description="Specific content type (e.g., 'mcq_single', 'short_notes')")
    difficulty_level: Optional[DifficultyLevel] = None
    estimated_time: Optional[int] = Field(None, description="Estimated time in minutes")


class ContentResponse(ContentBase):
    """Schema for content response"""
    id: str
    topic_id: str
    
    # Content (conditionally included based on permissions)
    content_blocks: Optional[List[Dict[str, Any]]] = None
    question_data: Optional[Dict[str, Any]] = None
    answer_data: Optional[Dict[str, Any]] = None
    
    # Metadata
    quality_score: Optional[float] = None
    reviewed: bool = False
    status: ContentStatus
    is_active: bool = True
    
    # Audit
    created_at: datetime
    updated_at: Optional[datetime] = None
    created_by: Optional[str] = None
    
    # Tags
    tags: List[str] = []
    
    class Config:
        from_attributes = True


class ContentListResponse(BaseModel):
    """Schema for paginated content list"""
    items: List[ContentResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class ContentCreate(ContentBase):
    """Schema for creating content"""
    topic_id: str
    content_blocks: Optional[List[Dict[str, Any]]] = None
    question_data: Optional[Dict[str, Any]] = None
    answer_data: Optional[Dict[str, Any]] = None
    tags: List[str] = []


class ContentUpdate(BaseModel):
    """Schema for updating content"""
    title: Optional[str] = None
    description: Optional[str] = None
    content_blocks: Optional[List[Dict[str, Any]]] = None
    question_data: Optional[Dict[str, Any]] = None
    answer_data: Optional[Dict[str, Any]] = None
    difficulty_level: Optional[DifficultyLevel] = None
    status: Optional[ContentStatus] = None
    tags: Optional[List[str]] = None


class GenerateContentRequest(BaseModel):
    """Schema for content generation request"""
    topic_id: str = Field(..., description="UUID of the topic to generate content for")
    content_type: str = Field(..., description="Type of content to generate (e.g., 'mcq_single', 'short_notes')")
    difficulty_level: Optional[DifficultyLevel] = Field(None, description="Target difficulty level")
    additional_instructions: Optional[str] = Field(None, description="Additional generation instructions")
    
    class Config:
        json_schema_extra = {
            "example": {
                "topic_id": "123e4567-e89b-12d3-a456-426614174000",
                "content_type": "mcq_single",
                "difficulty_level": "intermediate",
                "additional_instructions": "Focus on practical applications"
            }
        }


class GenerateContentResponse(BaseModel):
    """Schema for content generation response"""
    content_id: str = Field(..., description="UUID of the generated content")
    status: str = Field(..., description="Generation status (e.g., 'completed', 'failed')")
    content: Optional[ContentResponse] = Field(None, description="Generated content (if successful)")
    error: Optional[str] = Field(None, description="Error message (if failed)")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Generation metadata (tokens, cost, etc.)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "content_id": "987fcdeb-51a2-43f7-8765-1234567890ab",
                "status": "completed",
                "metadata": {
                    "model": "gpt-4o-mini",
                    "total_tokens": 523,
                    "cost": 0.000234
                }
            }
        }

