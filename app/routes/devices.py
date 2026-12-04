from fastapi import APIRouter, status

from app.models import (
    AlertResponse,
    DeviceCreate,
    DeviceResponse,
    DeviceSummary,
    StatusUpdate,
)
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import DeviceService
from app.services.probe import simulate_device_probe

router = APIRouter()
repository = InMemoryDeviceRepository()
service = DeviceService(repository)


@router.get("/health")
def health():
    return {"status": "ok"}


@router.post(
    "/devices",
    status_code=status.HTTP_201_CREATED,
    response_model=DeviceResponse,
    responses={409: {"description": "Device ID already exists"}},
)
def register_device(device: DeviceCreate):
    return service.register(device)


@router.get("/devices", response_model=list[DeviceResponse])
def list_devices():
    return service.list()


@router.get("/devices/summary", response_model=DeviceSummary)
def get_device_summary():
    return service.get_device_summary()


@router.get("/devices/{device_id}/probe")
async def probe_device(device_id: str):
    service.get(device_id)
    return await simulate_device_probe(device_id)


@router.get(
    "/devices/{device_id}",
    response_model=DeviceResponse,
    responses={404: {"description": "Device not found"}},
)
def get_device(device_id: str):
    return service.get(device_id)


@router.patch(
    "/devices/{device_id}/status",
    response_model=DeviceResponse,
    responses={404: {"description": "Device not found"}},
)
def update_device_status(device_id: str, status_update: StatusUpdate):
    return service.update_status(device_id, status_update)


@router.get("/alerts", response_model=list[AlertResponse])
def list_alerts():
    return repository.list_alerts()
