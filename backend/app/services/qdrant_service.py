"""
Qdrant vector storage service for content embeddings and semantic search
"""
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from qdrant_client.http.exceptions import UnexpectedResponse
from typing import List, Dict, Any, Optional
import logging
import httpx
from openai import OpenAI

from app.core.config import settings

logger = logging.getLogger(__name__)


class QdrantService:
    """Service for managing content embeddings in Qdrant"""
    
    def __init__(self):
        self.client = QdrantClient(url=settings.QDRANT_URL)
        self.collection_name = settings.QDRANT_COLLECTION
        self.embedding_dimension = 1536  # OpenAI ada-002 dimension
        self.openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)
        
    async def initialize(self):
        """Initialize Qdrant collection if it doesn't exist"""
        try:
            # Check if collection exists
            collections = self.client.get_collections().collections
            collection_names = [c.name for c in collections]
            
            if self.collection_name not in collection_names:
                logger.info(f"Creating Qdrant collection: {self.collection_name}")
                self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(
                        size=self.embedding_dimension,
                        distance=Distance.COSINE
                    )
                )
                logger.info(f"Collection {self.collection_name} created successfully")
            else:
                logger.info(f"Qdrant collection {self.collection_name} already exists")
                
        except Exception as e:
            logger.error(f"Error initializing Qdrant: {str(e)}", exc_info=True)
            raise
    
    def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding vector for text using OpenAI
        
        Args:
            text: Text to embed
            
        Returns:
            List of floats representing the embedding vector
        """
        try:
            response = self.openai_client.embeddings.create(
                model="text-embedding-ada-002",
                input=text
            )
            return response.data[0].embedding
            
        except Exception as e:
            logger.error(f"Error generating embedding: {str(e)}", exc_info=True)
            raise
    
    def _prepare_content_text(self, content_data: Dict[str, Any]) -> str:
        """
        Prepare content for embedding generation
        
        Combines title, description, and key content fields into searchable text
        """
        parts = []
        
        # Add title
        if content_data.get("title"):
            parts.append(f"Title: {content_data['title']}")
        
        # Add description
        if content_data.get("description"):
            parts.append(f"Description: {content_data['description']}")
        
        # Add content type and category
        parts.append(f"Type: {content_data.get('content_type', '')} "
                    f"Category: {content_data.get('content_category', '')}")
        
        # Extract text from content blocks
        content_blocks = content_data.get("content_blocks")
        if content_blocks:
            if isinstance(content_blocks, list):
                for block in content_blocks:
                    if isinstance(block, dict):
                        # For learning content (short notes, etc.)
                        if "summary" in block:
                            parts.append(f"Summary: {block['summary']}")
                        if "key_points" in block and isinstance(block["key_points"], list):
                            parts.append("Key Points: " + " ".join(block["key_points"]))
            elif isinstance(content_blocks, dict):
                if "summary" in content_blocks:
                    parts.append(f"Summary: {content_blocks['summary']}")
        
        # Extract text from question data
        question_data = content_data.get("question_data")
        if question_data and isinstance(question_data, dict):
            if "question" in question_data:
                parts.append(f"Question: {question_data['question']}")
            if "explanation" in question_data:
                parts.append(f"Explanation: {question_data['explanation']}")
        
        return " ".join(parts)
    
    async def store_content(
        self,
        content_id: str,
        topic_id: str,
        content_data: Dict[str, Any]
    ) -> bool:
        """
        Store content item in Qdrant with embedding
        
        Args:
            content_id: UUID of the content item
            topic_id: UUID of the related topic
            content_data: Content item data (title, description, content_blocks, etc.)
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Prepare text for embedding
            text_to_embed = self._prepare_content_text(content_data)
            
            # Generate embedding
            embedding = self.generate_embedding(text_to_embed)
            
            # Prepare payload with metadata
            payload = {
                "content_id": content_id,
                "topic_id": topic_id,
                "content_type": content_data.get("content_type", ""),
                "content_category": content_data.get("content_category", ""),
                "difficulty_level": content_data.get("difficulty_level", ""),
                "title": content_data.get("title", ""),
                "status": content_data.get("status", "draft"),
            }
            
            # Store in Qdrant
            self.client.upsert(
                collection_name=self.collection_name,
                points=[
                    PointStruct(
                        id=content_id,
                        vector=embedding,
                        payload=payload
                    )
                ]
            )
            
            logger.info(f"Stored content {content_id} in Qdrant")
            return True
            
        except Exception as e:
            logger.error(f"Error storing content in Qdrant: {str(e)}", exc_info=True)
            return False
    
    async def search_similar_content(
        self,
        query_text: Optional[str] = None,
        content_id: Optional[str] = None,
        limit: int = 10,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Search for similar content using semantic search
        
        Args:
            query_text: Text to search for (will be embedded)
            content_id: Find similar to this content ID
            limit: Maximum number of results
            filters: Optional filters (content_type, difficulty_level, etc.)
            
        Returns:
            List of similar content items with scores
        """
        try:
            # Generate query embedding
            if query_text:
                query_vector = self.generate_embedding(query_text)
            elif content_id:
                # Get the content's vector
                point = self.client.retrieve(
                    collection_name=self.collection_name,
                    ids=[content_id],
                    with_vectors=True
                )
                if not point:
                    return []
                query_vector = point[0].vector
            else:
                raise ValueError("Either query_text or content_id must be provided")
            
            # Prepare filters if provided
            search_filter = None
            if filters:
                # Convert filters to Qdrant format
                # This is simplified - can be enhanced with proper Filter objects
                pass
            
            # Search
            results = self.client.search(
                collection_name=self.collection_name,
                query_vector=query_vector,
                limit=limit,
                query_filter=search_filter
            )
            
            # Format results
            formatted_results = []
            for result in results:
                formatted_results.append({
                    "content_id": result.payload.get("content_id"),
                    "topic_id": result.payload.get("topic_id"),
                    "content_type": result.payload.get("content_type"),
                    "title": result.payload.get("title"),
                    "similarity_score": result.score,
                    **result.payload
                })
            
            return formatted_results
            
        except Exception as e:
            logger.error(f"Error searching in Qdrant: {str(e)}", exc_info=True)
            return []
    
    async def delete_content(self, content_id: str) -> bool:
        """Delete content from Qdrant"""
        try:
            self.client.delete(
                collection_name=self.collection_name,
                points_selector=[content_id]
            )
            logger.info(f"Deleted content {content_id} from Qdrant")
            return True
        except Exception as e:
            logger.error(f"Error deleting from Qdrant: {str(e)}", exc_info=True)
            return False


# Global service instance
_qdrant_service: Optional[QdrantService] = None


def get_qdrant_service() -> QdrantService:
    """Get or create Qdrant service instance"""
    global _qdrant_service
    if _qdrant_service is None:
        _qdrant_service = QdrantService()
    return _qdrant_service
