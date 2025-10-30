"""
Health check endpoints
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.config import settings
import httpx

router = APIRouter()


@router.get("")
async def health_check(db: Session = Depends(get_db)):
    """
    Comprehensive health check of the service and its dependencies.
    """
    status = {
        "service": settings.SERVICE_NAME,
        "status": "healthy",
        "version": settings.SERVICE_VERSION,
        "environment": settings.ENVIRONMENT,
        "dependencies": {}
    }
    
    # Check database
    try:
        db.execute("SELECT 1")
        status["dependencies"]["database"] = "healthy"
    except Exception as e:
        status["dependencies"]["database"] = f"unhealthy: {str(e)}"
        status["status"] = "degraded"
    
    # Check syllabus API
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{settings.SYLLABUS_API_URL}/health")
            if response.status_code == 200:
                status["dependencies"]["syllabus_api"] = "healthy"
            else:
                status["dependencies"]["syllabus_api"] = f"unhealthy: HTTP {response.status_code}"
                status["status"] = "degraded"
    except Exception as e:
        status["dependencies"]["syllabus_api"] = f"unreachable: {str(e)}"
        status["status"] = "degraded"
    
    return status


@router.get("/ready")
async def readiness_check(db: Session = Depends(get_db)):
    """
    Readiness check - returns 200 if service is ready to handle requests.
    """
    try:
        # Check if database is accessible
        db.execute("SELECT 1")
        return {"status": "ready"}
    except Exception as e:
        return {"status": "not ready", "reason": str(e)}


@router.get("/live")
async def liveness_check():
    """
    Liveness check - returns 200 if service is alive.
    """
    return {"status": "alive"}
