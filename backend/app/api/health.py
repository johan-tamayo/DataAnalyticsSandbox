"""Health check endpoint"""

from datetime import datetime
from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


class HealthResponse(BaseModel):
    """Health check response model"""

    status: str
    timestamp: datetime
    service: str
    version: str


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """
    Health check endpoint to verify the API is running.

    Returns:
        HealthResponse: Service status and metadata
    """
    return HealthResponse(
        status="healthy",
        timestamp=datetime.utcnow(),
        service="DataAnalyticsSandbox API",
        version="0.1.0",
    )
