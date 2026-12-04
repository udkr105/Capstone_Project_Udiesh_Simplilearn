import structlog

from app.events import create_offline_alert
from app.repositories.contracts import DeviceRepository


class DeviceAlreadyExistsError(Exception):
    def __init__(self, device_id: str) -> None:
        self.device_id = device_id
        super().__init__(f"Device '{device_id}' already exists")


class DeviceNotFoundError(Exception):
    def __init__(self, device_id: str) -> None:
        self.device_id = device_id
        super().__init__(f"Device '{device_id}' not found")


class DeviceService:
    def __init__(self, repository: DeviceRepository) -> None:
        self.repository = repository

    def register(self, device):
        if self.repository.get_device(device.device_id) is not None:
            raise DeviceAlreadyExistsError(device.device_id)

        structlog.get_logger("netpulse.service").info(
            "device_registration_requested",
            device_id=device.device_id,
        )
        registered = self.repository.add_device(device)
        structlog.get_logger("netpulse.service").info(
            "device_registered",
            device_id=device.device_id,
        )
        return registered

    def list(self):
        return self.repository.list_devices()

    def get(self, device_id):
        device = self.repository.get_device(device_id)
        if device is None:
            raise DeviceNotFoundError(device_id)
        return device

    def get_device_summary(self):
        devices = self.repository.list_devices()
        unique_types = {device["device_type"] for device in devices}

        return {
            "total_devices": len(devices),
            "online_count": sum(device["status"] == "online" for device in devices),
            "offline_count": sum(device["status"] == "offline" for device in devices),
            "device_types": sorted(unique_types),
        }

    def update_status(self, device_id, status_update):
        existing = self.repository.get_device(device_id)
        if existing is None:
            raise DeviceNotFoundError(device_id)

        if existing["status"] == "online" and status_update.status == "offline":
            updated = self.repository.update_status(device_id, status_update.status)
            create_offline_alert(self.repository, device_id)
            structlog.get_logger("netpulse.service").info(
                "device_status_changed",
                device_id=device_id,
                status=status_update.status,
            )
            return updated

        updated = self.repository.update_status(device_id, status_update.status)
        if existing["status"] != status_update.status:
            structlog.get_logger("netpulse.service").info(
                "device_status_changed",
                device_id=device_id,
                status=status_update.status,
            )
        return updated
