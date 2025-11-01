"""
API v1 Router - Main router for version 1 of the API
"""
from fastapi import APIRouter
from app.api.v1.endpoints import health, content, syllabus

router = APIRouter()

# Include endpoint routers
router.include_router(health.router, prefix="/health", tags=["Health"])
router.include_router(content.router, prefix="/content", tags=["Content"])
router.include_router(syllabus.router, tags=["Syllabus"])
