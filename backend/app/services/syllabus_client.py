"""
Syllabus Client - Interface to Syllabus API

This service provides a clean interface for fetching topic data from the
Syllabus backend service.
"""
import logging
from typing import Optional, Dict, Any
import httpx
from app.core.config import settings

logger = logging.getLogger(__name__)


class SyllabusAPIError(Exception):
    """Exception raised when Syllabus API call fails."""
    pass


class TopicNotFoundError(Exception):
    """Exception raised when a topic is not found."""
    pass


class SyllabusClient:
    """Client for interacting with the Syllabus API."""
    
    def __init__(self):
        """Initialize the Syllabus client."""
        self.base_url = settings.SYLLABUS_API_URL.rstrip("/")
        self.timeout = settings.SYLLABUS_API_TIMEOUT
        
        logger.info(f"Initialized SyllabusClient with base_url={self.base_url}")
    
    async def get_topic_by_id(self, topic_id: str) -> Dict[str, Any]:
        """
        Fetch topic data from Syllabus API.
        
        Args:
            topic_id: UUID of the topic to fetch
            
        Returns:
            Dict containing topic data with fields:
                - id: Topic UUID
                - title: Topic title
                - description: Topic description
                - learning_objectives: List of learning objectives
                - prerequisites: List of prerequisite topics
                - difficulty_level: Difficulty level (e.g., "beginner", "intermediate")
                - estimated_time_minutes: Estimated time to learn
                - tags: List of tags
                - parent_topic_id: Parent topic UUID (if any)
                - order_in_parent: Order within parent
                
        Raises:
            TopicNotFoundError: If topic doesn't exist
            SyllabusAPIError: If API call fails
        """
        url = f"{self.base_url}/api/v1/topics/{topic_id}"
        
        logger.info(f"Fetching topic: {topic_id} from {url}")
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(url)
                
                if response.status_code == 404:
                    logger.error(f"Topic not found: {topic_id}")
                    raise TopicNotFoundError(f"Topic {topic_id} not found")
                
                if response.status_code != 200:
                    logger.error(
                        f"Syllabus API returned {response.status_code}: {response.text}"
                    )
                    raise SyllabusAPIError(
                        f"Failed to fetch topic: HTTP {response.status_code}"
                    )
                
                topic_data = response.json()
                logger.info(f"Successfully fetched topic: {topic_data.get('title', topic_id)}")
                
                return topic_data
                
        except httpx.TimeoutException as e:
            logger.error(f"Timeout fetching topic {topic_id}: {str(e)}")
            raise SyllabusAPIError(f"Timeout connecting to Syllabus API: {str(e)}")
        except httpx.RequestError as e:
            logger.error(f"Request error fetching topic {topic_id}: {str(e)}")
            raise SyllabusAPIError(f"Failed to connect to Syllabus API: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error fetching topic {topic_id}: {str(e)}", exc_info=True)
            raise
    
    async def get_topic_with_context(self, topic_id: str) -> Dict[str, Any]:
        """
        Fetch topic with additional context (parent, prerequisites, etc.).
        
        This method fetches the topic and enriches it with related topics
        for better content generation.
        
        Args:
            topic_id: UUID of the topic
            
        Returns:
            Dict containing:
                - topic: Main topic data
                - parent: Parent topic data (if exists)
                - prerequisites: List of prerequisite topic data
                
        Raises:
            TopicNotFoundError: If topic doesn't exist
            SyllabusAPIError: If API call fails
        """
        # Fetch main topic
        topic = await self.get_topic_by_id(topic_id)
        
        result = {
            "topic": topic,
            "parent": None,
            "prerequisites": []
        }
        
        # Fetch parent topic if exists
        if topic.get("parent_topic_id"):
            try:
                parent = await self.get_topic_by_id(topic["parent_topic_id"])
                result["parent"] = parent
                logger.info(f"Fetched parent topic: {parent.get('title')}")
            except Exception as e:
                logger.warning(f"Failed to fetch parent topic: {str(e)}")
        
        # Fetch prerequisite topics
        prerequisite_ids = topic.get("prerequisites", [])
        for prereq_id in prerequisite_ids:
            try:
                prereq = await self.get_topic_by_id(prereq_id)
                result["prerequisites"].append(prereq)
                logger.info(f"Fetched prerequisite: {prereq.get('title')}")
            except Exception as e:
                logger.warning(f"Failed to fetch prerequisite {prereq_id}: {str(e)}")
        
        return result
    
    async def health_check(self) -> bool:
        """
        Check if Syllabus API is reachable.
        
        Returns:
            True if API is healthy, False otherwise
        """
        url = f"{self.base_url}/health"
        
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                response = await client.get(url)
                is_healthy = response.status_code == 200
                
                if is_healthy:
                    logger.info("Syllabus API health check: OK")
                else:
                    logger.warning(f"Syllabus API health check failed: {response.status_code}")
                
                return is_healthy
                
        except Exception as e:
            logger.error(f"Syllabus API health check failed: {str(e)}")
            return False


# Global instance
_syllabus_client: Optional[SyllabusClient] = None


def get_syllabus_client() -> SyllabusClient:
    """
    Get or create the global Syllabus client instance.
    
    Returns:
        SyllabusClient instance
    """
    global _syllabus_client
    if _syllabus_client is None:
        _syllabus_client = SyllabusClient()
    return _syllabus_client
