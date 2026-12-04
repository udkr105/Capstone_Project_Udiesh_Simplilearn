from fastapi import APIRouter, Depends

from app.db.database import get_session
from app.models import DeviceAnalyticsResponse
from app.repositories.analytics_repository import DeviceAnalyticsRepository


router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/devices", response_model=DeviceAnalyticsResponse)
def get_device_analytics(session=Depends(get_session, scope="function")):
    return DeviceAnalyticsRepository(session).get_analytics()
