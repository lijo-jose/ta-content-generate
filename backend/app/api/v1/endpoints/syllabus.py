"""
Syllabus hierarchy endpoints

These endpoints proxy requests to the Syllabus service to fetch
grades, subjects, chapters, and topics for content generation.
"""
import logging
from typing import List, Optional
from fastapi import APIRouter, HTTPException, Query
import httpx
from app.core.config import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/syllabus", tags=["syllabus"])


@router.get("/grades")
async def get_grades():
    """
    Get all available grades.
    
    Returns list of grades with id, name, and order.
    """
    url = f"{settings.SYLLABUS_API_URL}/api/v1/grades"
    
    try:
        async with httpx.AsyncClient(timeout=settings.SYLLABUS_API_TIMEOUT) as client:
            response = await client.get(url)
            
            if response.status_code != 200:
                logger.error(f"Syllabus API error: {response.status_code}")
                raise HTTPException(
                    status_code=response.status_code,
                    detail="Failed to fetch grades from Syllabus API"
                )
            
            return response.json()
            
    except httpx.TimeoutException:
        logger.error("Timeout connecting to Syllabus API")
        raise HTTPException(status_code=504, detail="Timeout connecting to Syllabus API")
    except httpx.RequestError as e:
        logger.error(f"Request error: {str(e)}")
        raise HTTPException(status_code=503, detail="Failed to connect to Syllabus API")


@router.get("/grades/{grade_id}/subjects")
async def get_subjects(grade_id: str):
    """
    Get all subjects for a specific grade.
    
    Args:
        grade_id: UUID of the grade
        
    Returns list of subjects with id, name, grade_id, and order.
    """
    url = f"{settings.SYLLABUS_API_URL}/api/v1/grades/{grade_id}/subjects"
    
    try:
        async with httpx.AsyncClient(timeout=settings.SYLLABUS_API_TIMEOUT) as client:
            response = await client.get(url)
            
            if response.status_code == 404:
                raise HTTPException(status_code=404, detail="Grade not found")
            
            if response.status_code != 200:
                logger.error(f"Syllabus API error: {response.status_code}")
                raise HTTPException(
                    status_code=response.status_code,
                    detail="Failed to fetch subjects from Syllabus API"
                )
            
            return response.json()
            
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="Timeout connecting to Syllabus API")
    except httpx.RequestError as e:
        logger.error(f"Request error: {str(e)}")
        raise HTTPException(status_code=503, detail="Failed to connect to Syllabus API")


@router.get("/subjects/{subject_id}/chapters")
async def get_chapters(subject_id: str):
    """
    Get all chapters for a specific subject.
    
    Args:
        subject_id: UUID of the subject
        
    Returns list of chapters with id, name, subject_id, and order.
    """
    url = f"{settings.SYLLABUS_API_URL}/api/v1/subjects/{subject_id}/chapters"
    
    try:
        async with httpx.AsyncClient(timeout=settings.SYLLABUS_API_TIMEOUT) as client:
            response = await client.get(url)
            
            if response.status_code == 404:
                raise HTTPException(status_code=404, detail="Subject not found")
            
            if response.status_code != 200:
                logger.error(f"Syllabus API error: {response.status_code}")
                raise HTTPException(
                    status_code=response.status_code,
                    detail="Failed to fetch chapters from Syllabus API"
                )
            
            return response.json()
            
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="Timeout connecting to Syllabus API")
    except httpx.RequestError as e:
        logger.error(f"Request error: {str(e)}")
        raise HTTPException(status_code=503, detail="Failed to connect to Syllabus API")


@router.get("/chapters/{chapter_id}/topics")
async def get_topics(chapter_id: str):
    """
    Get all topics for a specific chapter.
    
    Args:
        chapter_id: UUID of the chapter
        
    Returns list of topics with id, title, description, and order.
    """
    url = f"{settings.SYLLABUS_API_URL}/api/v1/chapters/{chapter_id}/topics"
    
    try:
        async with httpx.AsyncClient(timeout=settings.SYLLABUS_API_TIMEOUT) as client:
            response = await client.get(url)
            
            if response.status_code == 404:
                raise HTTPException(status_code=404, detail="Chapter not found")
            
            if response.status_code != 200:
                logger.error(f"Syllabus API error: {response.status_code}")
                raise HTTPException(
                    status_code=response.status_code,
                    detail="Failed to fetch topics from Syllabus API"
                )
            
            return response.json()
            
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="Timeout connecting to Syllabus API")
    except httpx.RequestError as e:
        logger.error(f"Request error: {str(e)}")
        raise HTTPException(status_code=503, detail="Failed to connect to Syllabus API")


@router.get("/topics/{topic_id}")
async def get_topic(topic_id: str):
    """
    Get detailed information about a specific topic.
    
    Args:
        topic_id: UUID of the topic
        
    Returns topic details with title, description, learning_objectives, etc.
    """
    url = f"{settings.SYLLABUS_API_URL}/api/v1/topics/{topic_id}"
    
    try:
        async with httpx.AsyncClient(timeout=settings.SYLLABUS_API_TIMEOUT) as client:
            response = await client.get(url)
            
            if response.status_code == 404:
                raise HTTPException(status_code=404, detail="Topic not found")
            
            if response.status_code != 200:
                logger.error(f"Syllabus API error: {response.status_code}")
                raise HTTPException(
                    status_code=response.status_code,
                    detail="Failed to fetch topic from Syllabus API"
                )
            
            return response.json()
            
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="Timeout connecting to Syllabus API")
    except httpx.RequestError as e:
        logger.error(f"Request error: {str(e)}")
        raise HTTPException(status_code=503, detail="Failed to connect to Syllabus API")
