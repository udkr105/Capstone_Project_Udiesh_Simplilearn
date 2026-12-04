from datetime import datetime, timezone

import structlog

from app.models import AlertResponse


def create_offline_alert(repository, device_id):
    alert = AlertResponse(
        device_id=device_id,
        message=f"Device {device_id} changed from online to offline",
        timestamp=datetime.now(timezone.utc),
    )
    saved = repository.save_alert(alert)
    structlog.get_logger("netpulse.alert").info(
        "offline_alert_created",
        device_id=device_id,
    )
    return saved
