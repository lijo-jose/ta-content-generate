"""
Pydantic schemas for LLM structured outputs

These schemas define the structure that OpenAI must follow when generating content.
They are used with OpenAI's Structured Outputs feature to ensure valid, type-safe responses.
"""
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Literal, Union, Annotated



# ============================================================================
# MCQ Single Answer
# ============================================================================

class MCQOption(BaseModel):
    """Single MCQ option."""
    model_config = ConfigDict(extra='forbid')
    
    text: str = Field(description="Option text in ContentRenderer format")
    is_correct: bool = Field(description="Whether this is the correct answer")


class MCQSingleAnswer(BaseModel):
    """Schema for MCQ single answer question."""
    model_config = ConfigDict(extra='forbid')
    
    question: str = Field(description="Question text in ContentRenderer format")
    options: List[MCQOption] = Field(
        description="List of 4 options (exactly 4)",
        min_length=4,
        max_length=4
    )
    explanation: str = Field(description="Explanation in ContentRenderer format")
    hint: str = Field(
        description="Hint in ContentRenderer format (use empty string if none)"
    )
    difficulty_level: str = Field(
        description="Difficulty: beginner, intermediate, or advanced"
    )
    tags: List[str] = Field(
        description="Relevant tags for classification (use empty list if none)"
    )


# ============================================================================
# Short Notes (Learning Content)
# ============================================================================

class ShortNotes(BaseModel):
    """Schema for short notes/summary content."""
    model_config = ConfigDict(extra='forbid')
    
    title: str = Field(description="Title of the notes")
    summary: str = Field(description="Brief summary in ContentRenderer format")
    key_points: List[str] = Field(
        description="List of 3-7 key points in ContentRenderer format",
        min_length=3,
        max_length=7
    )
    examples: List[str] = Field(
        description="List of examples in ContentRenderer format (use empty list if none)"
    )
    remember: str = Field(
        description="Memory tip in ContentRenderer format (use empty string if none)"
    )
    tags: List[str] = Field(
        description="Relevant tags (use empty list if none)"
    )


# ============================================================================
# Problem Solving
# ============================================================================

class ProblemSolvingStep(BaseModel):
    """Single step in problem solution."""
    model_config = ConfigDict(extra='forbid')
    
    step_number: int = Field(description="Step number (1, 2, 3, ...)")
    description: str = Field(description="Step description in ContentRenderer format")
    mathematical_work: str = Field(
        description="Math equations/work for this step in ContentRenderer format (use empty string if none)"
    )


class ProblemSolving(BaseModel):
    """Schema for problem-solving question."""
    model_config = ConfigDict(extra='forbid')
    
    problem_statement: str = Field(
        description="Problem statement in ContentRenderer format"
    )
    given_data: List[str] = Field(
        description="List of given information (use empty list if none)"
    )
    solution_steps: List[ProblemSolvingStep] = Field(
        description="Step-by-step solution",
        min_length=1
    )
    final_answer: str = Field(
        description="Final answer in ContentRenderer format"
    )
    key_concepts: List[str] = Field(
        description="Key concepts used in this problem (use empty list if none)"
    )
    difficulty_level: str = Field(
        description="Difficulty: beginner, intermediate, or advanced"
    )
    tags: List[str] = Field(
        description="Relevant tags (use empty list if none)"
    )


# ============================================================================
# Quick Reference (Formula/Fact Card)
# ============================================================================

class QuickReference(BaseModel):
    """Schema for quick reference card (formula, fact, definition)."""
    model_config = ConfigDict(extra='forbid')
    
    title: str = Field(description="Title/name of the concept")
    content: str = Field(description="Main content in ContentRenderer format")
    formula: str = Field(
        description="Formula in LaTeX format (use empty string if not applicable)"
    )
    when_to_use: str = Field(
        description="When to use this (use empty string if not applicable)"
    )
    example: str = Field(
        description="Brief example in ContentRenderer format (use empty string if none)"
    )
    related_concepts: List[str] = Field(
        description="Related concepts/topics (use empty list if none)"
    )
    tags: List[str] = Field(
        description="Relevant tags (use empty list if none)"
    )


# ============================================================================
# Q&A Pair
# ============================================================================

class QAPair(BaseModel):
    """Schema for question and answer pair."""
    model_config = ConfigDict(extra='forbid')
    
    question: str = Field(description="Question in ContentRenderer format")
    answer: str = Field(description="Answer in ContentRenderer format")
    explanation: str = Field(
        description="Additional explanation in ContentRenderer format (use empty string if none)"
    )
    difficulty_level: str = Field(
        description="Difficulty: beginner, intermediate, or advanced"
    )
    tags: List[str] = Field(
        description="Relevant tags (use empty list if none)"
    )


# ============================================================================
# Flashcard
# ============================================================================

class Flashcard(BaseModel):
    """Schema for flashcard (front/back)."""
    model_config = ConfigDict(extra='forbid')
    
    front: str = Field(description="Front of card in ContentRenderer format")
    back: str = Field(description="Back of card in ContentRenderer format")
    hint: str = Field(
        description="Hint in ContentRenderer format (use empty string if none)"
    )
    tags: List[str] = Field(
        description="Relevant tags (use empty list if none)"
    )


# ============================================================================
# Detailed Description (Long-form Content)
# ============================================================================

class DetailedSection(BaseModel):
    """Section in detailed description."""
    model_config = ConfigDict(extra='forbid')
    heading: str = Field(description="Section heading")
    content: str = Field(description="Section content in ContentRenderer format")

# Simplified block model (top-level)
class ContentBlockSimple(BaseModel):
    """Simplified content block supporting multiple types without union complexity."""
    model_config = ConfigDict(extra='forbid')
    type: Literal[
        "heading",
        "paragraph",
        "text",
        "math",
        "mixed",
        "markdown",
        "list",
        "code",
        "html",
        "svg"
    ]
    content: str = Field(description="Primary textual/content string (required for all block types)")
    level: Optional[int] = Field(default=None, ge=1, le=6, description="Heading level if type=heading")
    display: Optional[Literal["inline", "block"]] = Field(default=None, description="Math display mode if type=math")
    items: Optional[List[str]] = Field(default=None, description="List of items if type=list")
    ordered: Optional[bool] = Field(default=None, description="Whether list is ordered (type=list)")
    language: Optional[str] = Field(default=None, description="Programming language if type=code")


ContentBlock = ContentBlockSimple


class ContentRendererOutput(BaseModel):
    """Output format for ContentRenderer-compatible content."""
    model_config = ConfigDict(extra='forbid')
    
    blocks: List[ContentBlockSimple] = Field(
        min_length=1,
        description="Array of content blocks to render"
    )


# ============================================================================
# Schema Mapping
# ============================================================================

# Map content type to its corresponding schema (using ContentRenderer format)
CONTENT_TYPE_SCHEMAS = {
    "mcq_single": ContentRendererOutput,
    "short_notes": ContentRendererOutput,
    "problem_solving": ContentRendererOutput,
    "quick_reference": ContentRendererOutput,
    "qa_pair": ContentRendererOutput,
    "flashcard": ContentRendererOutput,
    "detailed_description": ContentRendererOutput,
}


# Manual JSON schema for ContentRendererOutput compatible with OpenAI
# Note: OpenAI's strict mode requires ALL defined properties to be in "required" array.
# We use a minimal schema with only type and content. Additional metadata can be
# embedded in the content string (e.g., "H1: Title" for headings, language on first line for code).
CONTENT_RENDERER_JSON_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "blocks": {
            "type": "array",
            "minItems": 1,
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "type": {
                        "type": "string",
                        "enum": [
                            "heading",
                            "paragraph",
                            "text",
                            "math",
                            "mixed",
                            "markdown",
                            "list",
                            "code",
                            "html",
                            "svg"
                        ],
                        "description": "Content block type"
                    },
                    "content": {
                        "type": "string",
                        "description": "Primary text content. For lists, use newline-separated items. For headings, prefix with level (e.g., 'H1: Title'). For code, include language as first line."
                    }
                },
                "required": ["type", "content"]
            }
        }
    },
    "required": ["blocks"],
}


def get_schema_for_content_type(content_type: str) -> type[BaseModel]:
    """
    Get the appropriate Pydantic schema for a content type.
    
    Args:
        content_type: Type of content (e.g., "mcq_single", "short_notes")
        
    Returns:
        Pydantic BaseModel class for the content type
        
    Raises:
        ValueError: If content type is not supported
    """
    schema = CONTENT_TYPE_SCHEMAS.get(content_type)
    if not schema:
        raise ValueError(
            f"Unsupported content type: {content_type}. "
            f"Supported types: {', '.join(CONTENT_TYPE_SCHEMAS.keys())}"
        )
    return schema
