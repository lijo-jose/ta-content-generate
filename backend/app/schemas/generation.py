"""
Pydantic schemas for LLM structured outputs

These schemas define the structure that OpenAI must follow when generating content.
They are used with OpenAI's Structured Outputs feature to ensure valid, type-safe responses.
"""
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional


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


class DetailedDescription(BaseModel):
    """Schema for detailed, long-form content."""
    model_config = ConfigDict(extra='forbid')
    
    title: str = Field(description="Title of the content")
    introduction: str = Field(description="Introduction in ContentRenderer format")
    sections: List[DetailedSection] = Field(
        description="Content sections",
        min_length=2
    )
    conclusion: str = Field(
        description="Conclusion in ContentRenderer format (use empty string if none)"
    )
    key_takeaways: List[str] = Field(
        description="Key takeaways (3-7 items)",
        min_length=3,
        max_length=7
    )
    further_reading: List[str] = Field(
        description="Suggestions for further reading (use empty list if none)"
    )
    tags: List[str] = Field(
        description="Relevant tags (use empty list if none)"
    )


# ============================================================================
# Schema Mapping
# ============================================================================

# Map content type to its corresponding schema
CONTENT_TYPE_SCHEMAS = {
    "mcq_single": MCQSingleAnswer,
    "short_notes": ShortNotes,
    "problem_solving": ProblemSolving,
    "quick_reference": QuickReference,
    "qa_pair": QAPair,
    "flashcard": Flashcard,
    "detailed_description": DetailedDescription,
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
