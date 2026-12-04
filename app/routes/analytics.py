from fastapi import APIRouter, Depends

from app.db.database import get_session
from app.models import DeviceAnalyticsResponse
from app.repositories.analytics_repository import DeviceAnalyticsRepository
from app.auth import get_current_user


router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/devices", response_model=DeviceAnalyticsResponse)
def get_device_analytics(
    session=Depends(get_session, scope="function"),
    _current_user=Depends(get_current_user),
):
    return DeviceAnalyticsRepository(session).get_analytics()
