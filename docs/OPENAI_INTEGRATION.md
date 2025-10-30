# OpenAI Integration - Structured Outputs

## Overview

This document specifies how we integrate with OpenAI's API, specifically using **Structured Outputs** (also called Response Format API) to ensure reliable, type-safe content generation.

**Last Updated:** October 30, 2025

---

## Why Structured Outputs?

Traditional approach (prompt engineering):
```python
# ❌ Old way - unreliable JSON parsing
prompt = "Generate a JSON object with these fields..."
response = openai.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": prompt}]
)
# Still get occasional parse errors, malformed JSON, etc.
```

**Structured Outputs approach:**
```python
# ✅ New way - guaranteed valid JSON matching schema
response = openai.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": prompt}],
    response_format={
        "type": "json_schema",
        "json_schema": {
            "name": "content_item",
            "strict": True,
            "schema": ContentItemSchema  # Pydantic model
        }
    }
)
```

**Benefits:**
- ✅ **Guaranteed valid JSON** - No more parsing errors
- ✅ **Schema enforcement** - Response matches our Pydantic models exactly
- ✅ **Type safety** - Automatic validation of all fields
- ✅ **Reduced tokens** - No need for extensive format instructions in prompts
- ✅ **Better reliability** - 100% structured output compliance

---

## Supported Models

OpenAI Structured Outputs is available on:
- ✅ `gpt-4o-mini` (2024-07-18 onwards)
- ✅ `gpt-4o` (2024-08-06 onwards)
- ✅ `gpt-4o-2024-08-06`

**Note:** Our default models (`gpt-4o-mini` and `gpt-4o`) support structured outputs.

---

## Implementation Plan

### Phase 2.1: LLM Service with Structured Outputs

**File:** `backend/app/services/llm_service.py`

```python
"""
LLM Service - OpenAI Integration with Structured Outputs
"""
from typing import Optional, Dict, Any, Type
from openai import OpenAI, AsyncOpenAI
from pydantic import BaseModel
import json
from app.core.config import settings
from app.schemas.content import ContentRenderer


class LLMService:
    """Service for generating content using OpenAI with structured outputs."""
    
    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self.sync_client = OpenAI(api_key=settings.OPENAI_API_KEY)
        
    async def generate_content(
        self,
        prompt: str,
        response_schema: Type[BaseModel],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Generate content using OpenAI with structured output.
        
        Args:
            prompt: The generation prompt
            response_schema: Pydantic model defining expected response structure
            model: OpenAI model to use (defaults from config)
            temperature: Randomness (0-2)
            max_tokens: Maximum tokens to generate
            
        Returns:
            Parsed and validated response as dict
            
        Raises:
            ValueError: If response doesn't match schema
            OpenAIError: If API call fails
        """
        model = model or settings.OPENAI_DEFAULT_MODEL
        
        try:
            # Convert Pydantic model to JSON Schema
            schema = response_schema.model_json_schema()
            
            # Call OpenAI with structured output
            response = await self.client.chat.completions.create(
                model=model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert educational content generator."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                response_format={
                    "type": "json_schema",
                    "json_schema": {
                        "name": response_schema.__name__.lower(),
                        "strict": True,
                        "schema": schema
                    }
                },
                temperature=temperature,
                max_tokens=max_tokens,
                timeout=settings.OPENAI_TIMEOUT
            )
            
            # Parse the response
            content = response.choices[0].message.content
            data = json.loads(content)
            
            # Validate against Pydantic model
            validated = response_schema.model_validate(data)
            
            # Track usage
            usage = response.usage
            cost = self._calculate_cost(model, usage)
            
            return {
                "data": validated.model_dump(),
                "metadata": {
                    "model": model,
                    "prompt_tokens": usage.prompt_tokens,
                    "completion_tokens": usage.completion_tokens,
                    "total_tokens": usage.total_tokens,
                    "cost": cost,
                    "finish_reason": response.choices[0].finish_reason
                }
            }
            
        except Exception as e:
            # Log error and re-raise
            logger.error(f"OpenAI generation failed: {str(e)}")
            raise
            
    def _calculate_cost(self, model: str, usage) -> float:
        """Calculate cost based on model and token usage."""
        # Pricing as of Oct 2024 (update as needed)
        pricing = {
            "gpt-4o": {"input": 2.50 / 1_000_000, "output": 10.00 / 1_000_000},
            "gpt-4o-mini": {"input": 0.15 / 1_000_000, "output": 0.60 / 1_000_000},
        }
        
        rates = pricing.get(model, pricing["gpt-4o-mini"])
        cost = (
            usage.prompt_tokens * rates["input"] +
            usage.completion_tokens * rates["output"]
        )
        return round(cost, 6)
```

---

## Response Schemas

We'll define Pydantic schemas that match our ContentRenderer format for each question type.

### Example: MCQ Single Answer Schema

```python
from pydantic import BaseModel, Field
from typing import List, Optional

class MCQOption(BaseModel):
    """Single MCQ option."""
    text: str = Field(description="Option text in ContentRenderer format")
    is_correct: bool = Field(description="Whether this is the correct answer")

class MCQQuestion(BaseModel):
    """Schema for MCQ single answer question."""
    question: str = Field(description="Question text in ContentRenderer format")
    options: List[MCQOption] = Field(
        description="List of 4 options",
        min_length=4,
        max_length=4
    )
    explanation: str = Field(description="Explanation in ContentRenderer format")
    hint: Optional[str] = Field(
        default=None,
        description="Optional hint in ContentRenderer format"
    )
    difficulty_level: str = Field(
        description="Difficulty: beginner, intermediate, or advanced"
    )
    tags: List[str] = Field(
        default=[],
        description="Relevant tags for classification"
    )
```

### Example: Problem Solving Schema

```python
class ProblemSolvingStep(BaseModel):
    """Single step in problem solution."""
    step_number: int
    description: str = Field(description="Step description in ContentRenderer format")
    mathematical_work: Optional[str] = Field(
        default=None,
        description="Math equations/work for this step"
    )

class ProblemSolving(BaseModel):
    """Schema for problem-solving question."""
    problem_statement: str = Field(
        description="Problem statement in ContentRenderer format"
    )
    given_data: List[str] = Field(
        description="List of given information"
    )
    solution_steps: List[ProblemSolvingStep] = Field(
        description="Step-by-step solution",
        min_length=1
    )
    final_answer: str = Field(
        description="Final answer in ContentRenderer format"
    )
    hint: Optional[str] = None
    common_mistakes: Optional[List[str]] = Field(
        default=None,
        description="Common mistakes students make"
    )
    difficulty_level: str
    tags: List[str] = []
```

---

## Prompt Engineering

Even with structured outputs, good prompts are essential. Here's our approach:

### Base System Prompt

```python
SYSTEM_PROMPT = """You are an expert educational content generator specializing in {subject} for {grade} students.

Your content must:
1. Be pedagogically sound and age-appropriate
2. Use clear, simple language
3. Include proper mathematical notation using LaTeX
4. Be culturally neutral and inclusive
5. Follow best practices in education

Content Format:
- Use ContentRenderer format for all text
- LaTeX math: inline ($...$), display ($$...$$)
- Lists: numbered or bulleted as appropriate
- Code blocks: ```language ... ``` when needed
"""
```

### Content-Type Specific Prompts

```python
MCQ_PROMPT_TEMPLATE = """Generate a multiple-choice question on the following topic:

Topic: {topic_name}
Description: {topic_description}
Learning Objectives: {learning_objectives}

Requirements:
- Difficulty: {difficulty_level}
- Create 4 options (1 correct, 3 plausible distractors)
- Ensure distractors represent common misconceptions
- Provide clear explanation of why answer is correct
- Include a helpful hint (optional)

Additional Context:
{additional_context}
"""

PROBLEM_SOLVING_PROMPT_TEMPLATE = """Generate a problem-solving question on the following topic:

Topic: {topic_name}
Description: {topic_description}
Learning Objectives: {learning_objectives}

Requirements:
- Difficulty: {difficulty_level}
- Create a realistic, engaging problem scenario
- Provide step-by-step solution (3-6 steps typical)
- Show all mathematical work clearly
- Explain reasoning at each step
- List common mistakes to avoid

Additional Context:
{additional_context}
"""
```

---

## Error Handling

### Validation Errors

```python
try:
    result = await llm_service.generate_content(
        prompt=prompt,
        response_schema=MCQQuestion,
        model="gpt-4o-mini"
    )
except ValidationError as e:
    # Schema validation failed
    logger.error(f"Response validation failed: {e}")
    # Could retry with different temperature or model
    
except OpenAIError as e:
    # API error (rate limit, timeout, etc.)
    logger.error(f"OpenAI API error: {e}")
    # Implement retry logic with exponential backoff
```

### Retry Strategy

```python
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=4, max=10)
)
async def generate_with_retry(self, *args, **kwargs):
    """Generate content with automatic retries."""
    return await self.generate_content(*args, **kwargs)
```

---

## Cost Tracking

### Per-Request Tracking

Every generation tracks:
- Model used
- Tokens (prompt + completion)
- Estimated cost
- Timestamp

Stored in `generation_metrics` table.

### Aggregation

```python
class CostTracker:
    """Track and aggregate OpenAI costs."""
    
    async def log_generation(
        self,
        request_id: str,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        cost: float
    ):
        """Log a generation event."""
        await self.db.execute(
            """
            INSERT INTO generation_metrics
            (request_id, model, prompt_tokens, completion_tokens, cost)
            VALUES ($1, $2, $3, $4, $5)
            """,
            request_id, model, prompt_tokens, completion_tokens, cost
        )
        
    async def get_daily_cost(self, date: str) -> float:
        """Get total cost for a specific day."""
        result = await self.db.fetchval(
            """
            SELECT SUM(cost)
            FROM generation_metrics
            WHERE DATE(created_at) = $1
            """,
            date
        )
        return result or 0.0
```

---

## Testing Strategy

### Unit Tests

```python
# Test with mock OpenAI responses
@pytest.mark.asyncio
async def test_generate_mcq_question():
    mock_response = {
        "question": "What is 2+2?",
        "options": [
            {"text": "3", "is_correct": False},
            {"text": "4", "is_correct": True},
            {"text": "5", "is_correct": False},
            {"text": "6", "is_correct": False}
        ],
        "explanation": "2+2 equals 4...",
        "difficulty_level": "beginner",
        "tags": ["arithmetic", "addition"]
    }
    
    # Mock the OpenAI client
    with patch('openai.AsyncOpenAI') as mock_client:
        mock_client.return_value.chat.completions.create = AsyncMock(
            return_value=create_mock_response(mock_response)
        )
        
        result = await llm_service.generate_content(
            prompt="Generate MCQ",
            response_schema=MCQQuestion
        )
        
        assert result["data"]["question"] == "What is 2+2?"
        assert len(result["data"]["options"]) == 4
```

### Integration Tests

```python
@pytest.mark.integration
@pytest.mark.asyncio
async def test_real_openai_generation():
    """Test actual OpenAI API call (requires API key)."""
    if not os.getenv("OPENAI_API_KEY"):
        pytest.skip("No API key")
        
    result = await llm_service.generate_content(
        prompt="Generate a simple addition MCQ for grade 1",
        response_schema=MCQQuestion,
        model="gpt-4o-mini"
    )
    
    # Validate structure
    assert "question" in result["data"]
    assert len(result["data"]["options"]) == 4
    assert result["metadata"]["total_tokens"] > 0
    assert result["metadata"]["cost"] > 0
```

---

## Configuration

### Environment Variables

```bash
# OpenAI Configuration
OPENAI_API_KEY=sk-your-actual-key-here
OPENAI_TIMEOUT=60
OPENAI_MAX_RETRIES=3

# Model Selection (all support structured outputs)
OPENAI_MODEL_SHORT_NOTES=gpt-4o-mini
OPENAI_MODEL_DETAILED=gpt-4o
OPENAI_MODEL_QUICK_REF=gpt-4o-mini
OPENAI_MODEL_QA=gpt-4o-mini
OPENAI_MODEL_PROBLEM=gpt-4o
OPENAI_MODEL_FLASHCARD=gpt-4o-mini
OPENAI_DEFAULT_MODEL=gpt-4o-mini

# Cost Controls
MAX_DAILY_COST=100.00  # USD
COST_ALERT_THRESHOLD=50.00  # USD
```

### Model Selection Logic

```python
def get_model_for_content_type(content_type: str, difficulty: str) -> str:
    """
    Select appropriate model based on content type and difficulty.
    
    Strategy:
    - Simple content (short notes, flashcards): gpt-4o-mini (cheaper)
    - Complex content (detailed explanations, hard problems): gpt-4o (better)
    """
    if content_type in ["short_notes", "flashcard", "quick_reference"]:
        return settings.OPENAI_MODEL_SHORT_NOTES
        
    if content_type == "problem_solving" and difficulty == "advanced":
        return settings.OPENAI_MODEL_PROBLEM
        
    if content_type == "detailed_description":
        return settings.OPENAI_MODEL_DETAILED
        
    return settings.OPENAI_DEFAULT_MODEL
```

---

## Migration Path

### Current State (Phase 1)
- ✅ OpenAI client configured
- ✅ API key in environment
- ✅ Model selection by content type

### Phase 2 Tasks
- [ ] Implement `LLMService` with structured outputs
- [ ] Define response schemas for each content type
- [ ] Create prompt templates
- [ ] Implement retry logic
- [ ] Add cost tracking
- [ ] Write unit tests with mocks
- [ ] Run integration tests

### Testing Checklist
- [ ] Verify structured outputs work with our schemas
- [ ] Test all content types
- [ ] Validate ContentRenderer format in responses
- [ ] Test LaTeX generation quality
- [ ] Verify cost tracking accuracy
- [ ] Test retry logic
- [ ] Load test (rate limits, concurrent requests)

---

## References

- [OpenAI Structured Outputs Documentation](https://platform.openai.com/docs/guides/structured-outputs)
- [JSON Schema Specification](https://json-schema.org/)
- [Pydantic JSON Schema](https://docs.pydantic.dev/latest/concepts/json_schema/)
- [OpenAI Python SDK](https://github.com/openai/openai-python)

---

## Next Steps

1. **Implement LLMService** (Week 3)
   - Core service class
   - Response schema definitions
   - Prompt templates
   
2. **Integration Testing** (Week 3-4)
   - Test with real OpenAI API
   - Validate output quality
   - Measure costs
   
3. **Content Generation Endpoint** (Week 4)
   - Integrate LLMService
   - Add validation layer
   - Store in database

---

**Status:** 📝 Documented - Ready for Phase 2 Implementation
