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
