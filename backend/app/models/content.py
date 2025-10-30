"""
SQLAlchemy models for Content Generator
"""
from sqlalchemy import Column, String, Integer, Boolean, DECIMAL, TIMESTAMP, Text, CheckConstraint, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB, ARRAY
from sqlalchemy.sql import func
import uuid

from app.core.database import Base


class ContentItem(Base):
    """Content items table - stores all generated content"""
    
    __tablename__ = "content_items"
    
    # Identity
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Relationships (no FK since syllabus is in different service/database)
    topic_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    
    # Content Classification
    content_category = Column(
        String(50), 
        nullable=False,
        index=True
    )
    content_type = Column(String(50), nullable=False, index=True)
    
    # Metadata
    title = Column(String(255), nullable=False)
    description = Column(Text)
    
    # Content Structure
    content_blocks = Column(JSONB)  # For learning content (ContentRenderer format)
    question_data = Column(JSONB)   # For assessment content (question only)
    answer_data = Column(JSONB)     # For assessment content (answer separate)
    
    # Common metadata
    difficulty_level = Column(String(20))
    estimated_time = Column(Integer)  # in minutes
    
    # LLM generation metadata
    model_used = Column(String(50))
    prompt_version = Column(String(20))
    generation_tokens = Column(Integer)
    generation_cost = Column(DECIMAL(10, 6))
    
    # Quality & review
    quality_score = Column(DECIMAL(3, 2))
    reviewed = Column(Boolean, default=False)
    reviewed_by = Column(String(100))
    reviewed_at = Column(TIMESTAMP(timezone=True))
    
    # Status & lifecycle
    status = Column(String(20), default='draft', index=True)
    is_active = Column(Boolean, default=True, index=True)
    deleted_at = Column(TIMESTAMP(timezone=True))
    
    # Audit
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), onupdate=func.now())
    created_by = Column(String(100))
    
    # Extensibility
    meta_data = Column(JSONB, default={})
    
    # Tags
    tags = Column(ARRAY(String), default=[])
    
    # Constraints
    __table_args__ = (
        CheckConstraint(
            content_category.in_(['learning', 'assessment', 'reference', 'composite']),
            name='check_content_category'
        ),
        CheckConstraint(
            difficulty_level.in_(['beginner', 'intermediate', 'advanced', 'expert']),
            name='check_difficulty_level'
        ),
        CheckConstraint(
            status.in_(['draft', 'review', 'published', 'archived']),
            name='check_status'
        ),
        Index('idx_content_items_tags', tags, postgresql_using='gin'),
        Index('idx_content_items_question_data', question_data, postgresql_using='gin'),
    )


class ContentVersion(Base):
    """Content versions table - tracks content evolution"""
    
    __tablename__ = "content_versions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    content_item_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    version_number = Column(Integer, nullable=False)
    
    # Snapshot of content
    content_blocks = Column(JSONB)
    question_data = Column(JSONB)
    answer_data = Column(JSONB)
    title = Column(String(255))
    
    # Version metadata
    change_description = Column(Text)
    model_used = Column(String(50))
    generation_tokens = Column(Integer)
    
    # Audit
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    created_by = Column(String(100))


class GenerationRequest(Base):
    """Generation requests table - tracks LLM generation requests"""
    
    __tablename__ = "generation_requests"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Request context
    topic_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    content_type = Column(String(50), nullable=False)
    
    # Request parameters
    prompt_template = Column(String(100))
    model = Column(String(50))
    temperature = Column(DECIMAL(3, 2))
    max_tokens = Column(Integer)
    
    # Request data
    full_prompt = Column(Text)
    system_message = Column(Text)
    
    # Response data
    response_text = Column(Text)
    content_item_id = Column(UUID(as_uuid=True))
    
    # Metrics
    tokens_used = Column(Integer)
    cost = Column(DECIMAL(10, 6))
    latency_ms = Column(Integer)
    
    # Status
    status = Column(String(20), default='pending', index=True)
    error_message = Column(Text)
    
    # Timestamps
    requested_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), index=True)
    completed_at = Column(TIMESTAMP(timezone=True))
    
    __table_args__ = (
        CheckConstraint(
            status.in_(['pending', 'success', 'failed', 'timeout']),
            name='check_request_status'
        ),
    )


class GenerationMetrics(Base):
    """Generation metrics table - aggregate metrics"""
    
    __tablename__ = "generation_metrics"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    date = Column(TIMESTAMP(timezone=True), nullable=False, index=True)
    content_type = Column(String(50))
    model = Column(String(50))
    
    # Aggregate metrics
    total_requests = Column(Integer, default=0)
    successful_requests = Column(Integer, default=0)
    failed_requests = Column(Integer, default=0)
    
    total_tokens = Column(Integer, default=0)
    total_cost = Column(DECIMAL(10, 2), default=0.00)
    
    avg_quality_score = Column(DECIMAL(3, 2))
    avg_latency_ms = Column(Integer)
    
    # Timestamps
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), onupdate=func.now())
