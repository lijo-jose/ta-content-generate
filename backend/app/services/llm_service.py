"""
LLM Service - OpenAI Integration with Structured Outputs

This service handles all interactions with OpenAI's API, using Structured Outputs
to ensure reliable, type-safe content generation.
"""
import json
import logging
from typing import Optional, Dict, Any, Type
from openai import AsyncOpenAI, OpenAI
from pydantic import BaseModel
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
)
from app.core.config import settings
from app.schemas.generation import ContentRendererOutput, CONTENT_RENDERER_JSON_SCHEMA

logger = logging.getLogger(__name__)


class LLMService:
    """Service for generating content using OpenAI with structured outputs."""
    
    def __init__(self):
        """Initialize the LLM service with OpenAI clients."""
        self.client = AsyncOpenAI(
            api_key=settings.OPENAI_API_KEY,
            timeout=settings.OPENAI_TIMEOUT,
            max_retries=0,  # We handle retries ourselves with tenacity
        )
        self.sync_client = OpenAI(
            api_key=settings.OPENAI_API_KEY,
            timeout=settings.OPENAI_TIMEOUT,
            max_retries=0,
        )
    
    @retry(
        retry=retry_if_exception_type((Exception,)),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    async def generate_content(
        self,
        prompt: str,
        response_schema: Type[BaseModel],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        system_prompt: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Generate content using OpenAI with structured output.
        
        Args:
            prompt: The generation prompt
            response_schema: Pydantic model defining expected response structure
            model: OpenAI model to use (defaults from config)
            temperature: Randomness (0-2, default 0.7)
            max_tokens: Maximum tokens to generate
            system_prompt: Optional system prompt override
            
        Returns:
            Dict containing:
                - data: Parsed and validated response
                - metadata: Token usage, cost, model info
            
        Raises:
            ValueError: If response doesn't match schema
            Exception: If API call fails after retries
        """
        model = model or settings.OPENAI_DEFAULT_MODEL
        system_prompt = system_prompt or "You are an expert educational content generator creating high-quality learning materials."
        
        logger.info(f"Generating content with model={model}, schema={response_schema.__name__}")
        
        try:
            # Convert Pydantic model to JSON Schema (or use manual schema for ContentRenderer)
            if response_schema is ContentRendererOutput:
                schema = CONTENT_RENDERER_JSON_SCHEMA
            else:
                schema = response_schema.model_json_schema()
            
            # Debug: Log the generated schema
            logger.info(f"Generated JSON schema: {json.dumps(schema, indent=2)}")
            
            # Prepare request parameters for Responses API
            # Note: For structured outputs, we need to pass instructions + input
            request_params = {
                "model": model,
                "instructions": system_prompt,
                "input": prompt,  # Can be a string or list of items
                "text": {
                    "format": {
                        "type": "json_schema",
                        "name": response_schema.__name__.lower(),
                        "schema": schema
                    }
                },
                "temperature": temperature,
            }
            
            # Add max_output_tokens if specified
            if max_tokens:
                request_params["max_output_tokens"] = max_tokens
            
            # Try Responses API first, fallback to Chat Completions if not available
            try:
                # Call OpenAI Responses API (new unified API)
                response = await self.client.responses.create(
                    **request_params
                )
                
                # Extract response content from output_text
                content = response.output_text
                if not content:
                    raise ValueError("Empty response from OpenAI")
                    
            except AttributeError:
                # Fallback to Chat Completions API if Responses API not available
                logger.warning("Responses API not available, falling back to Chat Completions")
                
                chat_params = {
                    "model": model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": prompt}
                    ],
                    "response_format": {
                        "type": "json_schema",
                        "json_schema": {
                            "name": response_schema.__name__.lower(),
                            "strict": True,
                            "schema": schema
                        }
                    },
                    "temperature": temperature,
                }
                
                if max_tokens:
                    chat_params["max_tokens"] = max_tokens
                
                response = await self.client.chat.completions.create(**chat_params)
                content = response.choices[0].message.content
                if not content:
                    raise ValueError("Empty response from OpenAI")
            
            # Parse JSON
            data = json.loads(content)
            
            # Validate against Pydantic model
            validated = response_schema.model_validate(data)
            
            # Calculate cost
            usage = response.usage
            cost = self._calculate_cost(model, usage) if usage else 0.0
            
            # Prepare result
            result = {
                "data": validated.model_dump(),
                "metadata": {
                    "model": model,
                    "prompt_tokens": usage.input_tokens if usage else 0,
                    "completion_tokens": usage.output_tokens if usage else 0,
                    "total_tokens": usage.total_tokens if usage else 0,
                    "cost": cost,
                    "finish_reason": getattr(response, 'finish_reason', 'stop'),
                }
            }
            
            logger.info(
                f"Generation successful: {usage.total_tokens if usage else 0} tokens, "
                f"${cost:.4f}"
            )
            
            return result
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse OpenAI response as JSON: {str(e)}")
            raise ValueError(f"Invalid JSON response from OpenAI: {str(e)}")
        except Exception as e:
            logger.error(f"OpenAI generation failed: {str(e)}", exc_info=True)
            raise
    
    def _calculate_cost(self, model: str, usage) -> float:
        """
        Calculate cost based on model and token usage.
        
        Pricing as of October 2024 (per 1M tokens):
        - gpt-4o: $2.50 input, $10.00 output
        - gpt-4o-mini: $0.15 input, $0.60 output
        
        Args:
            model: Model name used
            usage: Usage object from OpenAI response
            
        Returns:
            Cost in USD
        """
        # Pricing per 1M tokens
        pricing = {
            "gpt-4o": {"input": 2.50 / 1_000_000, "output": 10.00 / 1_000_000},
            "gpt-4o-mini": {"input": 0.15 / 1_000_000, "output": 0.60 / 1_000_000},
            "gpt-4o-2024-08-06": {"input": 2.50 / 1_000_000, "output": 10.00 / 1_000_000},
        }
        
        # Default to gpt-4o-mini pricing if model not found
        rates = pricing.get(model, pricing["gpt-4o-mini"])
        
        # Handle both old (prompt_tokens/completion_tokens) and new (input_tokens/output_tokens) field names
        input_tokens = getattr(usage, 'input_tokens', None) or getattr(usage, 'prompt_tokens', 0)
        output_tokens = getattr(usage, 'output_tokens', None) or getattr(usage, 'completion_tokens', 0)
        
        cost = (
            input_tokens * rates["input"] +
            output_tokens * rates["output"]
        )
        
        return round(cost, 6)
    
    def sync_generate_content(
        self,
        prompt: str,
        response_schema: Type[BaseModel],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        system_prompt: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Synchronous version of generate_content for non-async contexts.
        
        See generate_content() for parameter details.
        """
        model = model or settings.OPENAI_DEFAULT_MODEL
        system_prompt = system_prompt or "You are an expert educational content generator creating high-quality learning materials."
        
        logger.info(f"[Sync] Generating content with model={model}, schema={response_schema.__name__}")
        
        try:
            schema = response_schema.model_json_schema()
            
            # Prepare request parameters for Responses API
            request_params = {
                "model": model,
                "instructions": system_prompt,
                "input": prompt,
                "text": {
                    "format": {
                        "type": "json_schema",
                        "name": response_schema.__name__.lower(),
                        "schema": schema
                    }
                },
                "temperature": temperature,
            }
            
            if max_tokens:
                request_params["max_output_tokens"] = max_tokens
            
            response = self.sync_client.responses.create(
                **request_params
            )
            
            content = response.output_text
            if not content:
                raise ValueError("Empty response from OpenAI")
            
            data = json.loads(content)
            validated = response_schema.model_validate(data)
            
            usage = response.usage
            cost = self._calculate_cost(model, usage) if usage else 0.0
            
            result = {
                "data": validated.model_dump(),
                "metadata": {
                    "model": model,
                    "prompt_tokens": usage.input_tokens if usage else 0,
                    "completion_tokens": usage.output_tokens if usage else 0,
                    "total_tokens": usage.total_tokens if usage else 0,
                    "cost": cost,
                    "finish_reason": getattr(response, 'finish_reason', 'stop'),
                }
            }
            
            logger.info(
                f"[Sync] Generation successful: {usage.total_tokens if usage else 0} tokens, "
                f"${cost:.4f}"
            )
            
            return result
            
        except Exception as e:
            logger.error(f"[Sync] OpenAI generation failed: {str(e)}", exc_info=True)
            raise


# Global instance
_llm_service: Optional[LLMService] = None


def get_llm_service() -> LLMService:
    """
    Get or create the global LLM service instance.
    
    Returns:
        LLMService instance
    """
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service
