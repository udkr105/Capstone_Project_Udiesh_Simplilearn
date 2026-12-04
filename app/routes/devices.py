from typing import Literal

from fastapi import APIRouter, Depends, Query, status

from app.models import (
    AlertResponse,
    DeviceCreate,
    DeviceResponse,
    DeviceSummary,
    StatusUpdate,
)
from app.db.database import get_session
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import DeviceService
from app.services.probe import simulate_device_probe
from app.auth import get_current_user, require_admin

router = APIRouter()


def get_service(session=Depends(get_session, scope="function")):
    return DeviceService(SQLAlchemyDeviceRepository(session))


@router.get("/health")
def health():
    return {"status": "ok"}


@router.post(
    "/devices",
    status_code=status.HTTP_201_CREATED,
    response_model=DeviceResponse,
    responses={409: {"description": "Device ID already exists"}},
)
def register_device(
    device: DeviceCreate,
    service=Depends(get_service),
    _admin=Depends(require_admin),
):
    return service.register(device)


@router.get("/devices", response_model=list[DeviceResponse])
def list_devices(
    status_filter: Literal["online", "offline"] | None = Query(default=None, alias="status"),
    device_type: Literal["router", "switch", "server"] | None = None,
    search: str | None = None,
    limit: int | None = Query(default=None, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    service=Depends(get_service),
    _current_user=Depends(get_current_user),
):
    return service.list(
        status=status_filter,
        device_type=device_type,
        search=search,
        limit=limit,
        offset=offset,
    )


@router.get("/devices/summary", response_model=DeviceSummary)
def get_device_summary(
    service=Depends(get_service),
    _current_user=Depends(get_current_user),
):
    return service.get_device_summary()


@router.get("/devices/{device_id}/probe")
async def probe_device(
    device_id: str,
    service=Depends(get_service),
    _current_user=Depends(get_current_user),
):
    service.get(device_id)
    return await simulate_device_probe(device_id)


@router.get(
    "/devices/{device_id}",
    response_model=DeviceResponse,
    responses={404: {"description": "Device not found"}},
)
def get_device(
    device_id: str,
    service=Depends(get_service),
    _current_user=Depends(get_current_user),
):
    return service.get(device_id)


@router.patch(
    "/devices/{device_id}/status",
    response_model=DeviceResponse,
    responses={404: {"description": "Device not found"}},
)
def update_device_status(
    device_id: str,
    status_update: StatusUpdate,
    service=Depends(get_service),
    _admin=Depends(require_admin),
):
    return service.update_status(device_id, status_update)


@router.get("/alerts", response_model=list[AlertResponse])
def list_alerts(
    service=Depends(get_service),
    _current_user=Depends(get_current_user),
):
    repository = service.repository
    return repository.list_alerts()
