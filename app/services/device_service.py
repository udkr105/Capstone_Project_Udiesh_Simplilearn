from app.events import create_offline_alert
from app.repositories.contracts import DeviceRepository


class DeviceAlreadyExistsError(Exception):
    pass


class DeviceNotFoundError(Exception):
    pass


class DeviceService:
    def __init__(self, repository: DeviceRepository) -> None:
        self.repository = repository

    def register(self, device):
        if self.repository.get_device(device.device_id) is not None:
            raise DeviceAlreadyExistsError(
                f"Device '{device.device_id}' already exists"
            )
        return self.repository.add_device(device)

    def list(self):
        return self.repository.list_devices()

    def get(self, device_id):
        device = self.repository.get_device(device_id)
        if device is None:
            raise DeviceNotFoundError(f"Device '{device_id}' not found")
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
            raise DeviceNotFoundError(f"Device '{device_id}' not found")

        if existing["status"] == "online" and status_update.status == "offline":
            updated = self.repository.update_status(device_id, status_update.status)
            create_offline_alert(self.repository, device_id)
            return updated

        return self.repository.update_status(device_id, status_update.status)
