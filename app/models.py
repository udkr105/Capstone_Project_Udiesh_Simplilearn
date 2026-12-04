from datetime import datetime
from ipaddress import IPv4Address
from typing import Literal

from pydantic import BaseModel, field_validator


class DeviceCreate(BaseModel):
    device_id: str
    name: str
    device_type: Literal["router", "switch", "server"]
    ip_address: str
    status: Literal["online", "offline"] = "online"

    @field_validator("ip_address")
    @classmethod
    def validate_ipv4(cls, value: str) -> str:
        try:
            address = IPv4Address(value)
        except ValueError as error:
            raise ValueError("ip_address must be a valid IPv4 address") from error

        if "/" in value:
            raise ValueError("ip_address must not include a CIDR prefix")

        return str(address)


class DeviceResponse(BaseModel):
    device_id: str
    name: str
    device_type: Literal["router", "switch", "server"]
    ip_address: str
    status: Literal["online", "offline"]


class StatusUpdate(BaseModel):
    status: Literal["online", "offline"]


class AlertResponse(BaseModel):
    device_id: str
    message: str
    timestamp: datetime


class DeviceSummary(BaseModel):
    total_devices: int
    online_count: int
    offline_count: int
    device_types: list[str]


class DeviceTypeStatusCount(BaseModel):
    device_type: str
    online: int
    offline: int
    total: int


class DeviceAlertCount(BaseModel):
    device_id: str
    name: str
    alert_count: int


class LatestAlert(BaseModel):
    device_id: str
    name: str
    message: str
    timestamp: datetime


class DeviceAnalyticsResponse(BaseModel):
    total_devices: int
    online_devices: int
    offline_devices: int
    condition_match_count: int
    device_type_counts: list[DeviceTypeStatusCount]
    total_alerts: int
    alert_counts_by_device: list[DeviceAlertCount]
    repeated_alert_devices: list[DeviceAlertCount]
    latest_alerts: list[LatestAlert]