import asyncio

import pytest

from app.models import DeviceCreate, StatusUpdate
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)
from app.services.probe import simulate_device_probe


def make_device(
    device_id: str,
    device_type: str = "router",
    ip_address: str = "192.168.10.1",
    status: str = "online",
) -> DeviceCreate:
    return DeviceCreate(
        device_id=device_id,
        name=f"Device {device_id}",
        device_type=device_type,
        ip_address=ip_address,
        status=status,
    )


def test_empty_device_summary():
    service = DeviceService(InMemoryDeviceRepository())

    assert service.get_device_summary() == {
        "total_devices": 0,
        "online_count": 0,
        "offline_count": 0,
        "device_types": [],
    }


def test_populated_summary_and_sorted_unique_types():
    repository = InMemoryDeviceRepository()
    service = DeviceService(repository)
    service.register(make_device("RTR-101", "router", "192.168.10.1", "online"))
    service.register(make_device("SW-102", "switch", "192.168.10.2", "offline"))
    service.register(make_device("RTR-103", "router", "192.168.10.3", "online"))

    assert service.get_device_summary() == {
        "total_devices": 3,
        "online_count": 2,
        "offline_count": 1,
        "device_types": ["router", "switch"],
    }


def test_duplicate_device_raises_domain_exception():
    service = DeviceService(InMemoryDeviceRepository())
    service.register(make_device("RTR-101"))

    with pytest.raises(DeviceAlreadyExistsError):
        service.register(make_device("RTR-101"))


def test_missing_device_raises_domain_exception():
    service = DeviceService(InMemoryDeviceRepository())

    with pytest.raises(DeviceNotFoundError):
        service.get("UNKNOWN")


def test_repeated_offline_update_creates_one_alert():
    repository = InMemoryDeviceRepository()
    service = DeviceService(repository)
    service.register(make_device("RTR-101"))

    service.update_status("RTR-101", StatusUpdate(status="offline"))
    service.update_status("RTR-101", StatusUpdate(status="offline"))

    assert len(repository.list_alerts()) == 1


def test_initial_offline_registration_creates_no_alert():
    repository = InMemoryDeviceRepository()
    service = DeviceService(repository)
    service.register(make_device("RTR-101", status="offline"))

    assert repository.list_alerts() == []


def test_list_filters_searches_sorts_and_paginates():
    repository = InMemoryDeviceRepository()
    service = DeviceService(repository)
    service.register(make_device("RTR-103", "router", "192.168.10.3", "offline"))
    service.register(make_device("SW-102", "switch", "192.168.10.2", "online"))
    service.register(make_device("RTR-101", "router", "192.168.10.1", "online"))

    assert [device["device_id"] for device in service.list(status="offline")] == ["RTR-103"]
    assert [device["device_id"] for device in service.list(search="RTR")] == ["RTR-101", "RTR-103"]
    assert [device["device_id"] for device in service.list(limit=1, offset=1)] == ["RTR-103"]


def test_simulate_device_probe():
    result = asyncio.run(simulate_device_probe("RTR-101"))

    assert result == {
        "device_id": "RTR-101",
        "reachable": True,
        "simulated": True,
    }
