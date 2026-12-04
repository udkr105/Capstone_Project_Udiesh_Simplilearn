from copy import deepcopy


class InMemoryDeviceRepository:
    def __init__(self) -> None:
        self.devices = {}
        self.alerts = []

    def add_device(self, device):
        record = device.model_dump() if hasattr(device, "model_dump") else deepcopy(device)
        self.devices[record["device_id"]] = deepcopy(record)
        return deepcopy(record)

    def list_devices(self):
        return deepcopy(list(self.devices.values()))

    def get_device(self, device_id):
        record = self.devices.get(device_id)
        return deepcopy(record) if record is not None else None

    def update_status(self, device_id, status):
        self.devices[device_id]["status"] = status
        return deepcopy(self.devices[device_id])

    def save_alert(self, alert):
        record = alert.model_dump() if hasattr(alert, "model_dump") else deepcopy(alert)
        self.alerts.append(deepcopy(record))
        return deepcopy(record)

    def list_alerts(self):
        return deepcopy(self.alerts)
