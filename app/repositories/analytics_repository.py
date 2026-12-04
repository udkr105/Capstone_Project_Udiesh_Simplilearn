from datetime import datetime

from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.orm import Session

from app.db.models import AlertRow, DeviceRow


class DeviceAnalyticsRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_analytics(self):
        total_devices = self.session.scalar(select(func.count(DeviceRow.device_id))) or 0
        online_devices = self.session.scalar(
            select(func.count(DeviceRow.device_id)).where(DeviceRow.status == "online")
        ) or 0
        offline_devices = self.session.scalar(
            select(func.count(DeviceRow.device_id)).where(DeviceRow.status == "offline")
        ) or 0

        grouped_rows = self.session.execute(
            select(
                DeviceRow.device_type,
                func.sum(case((DeviceRow.status == "online", 1), else_=0)),
                func.sum(case((DeviceRow.status == "offline", 1), else_=0)),
                func.count(DeviceRow.device_id),
            )
            .group_by(DeviceRow.device_type)
            .order_by(DeviceRow.device_type)
        ).all()

        condition_match_count = self.session.scalar(
            select(func.count(DeviceRow.device_id)).where(
                or_(
                    and_(DeviceRow.device_type == "router", DeviceRow.status == "online"),
                    and_(DeviceRow.device_type == "server", DeviceRow.status == "offline"),
                )
            )
        ) or 0

        device_type_counts = [
            {
                "device_type": row[0],
                "online": int(row[1] or 0),
                "offline": int(row[2] or 0),
                "total": int(row[3]),
            }
            for row in grouped_rows
        ]

        total_alerts = self.session.scalar(select(func.count(AlertRow.id))) or 0

        alert_counts = self.session.execute(
            select(
                DeviceRow.device_id,
                DeviceRow.name,
                func.count(AlertRow.id).label("alert_count"),
            )
            .outerjoin(AlertRow, AlertRow.device_id == DeviceRow.device_id)
            .group_by(DeviceRow.device_id, DeviceRow.name)
            .order_by(DeviceRow.device_id)
        ).all()

        alert_counts_by_device = [
            {
                "device_id": row[0],
                "name": row[1],
                "alert_count": int(row[2]),
            }
            for row in alert_counts
        ]

        repeated_rows = self.session.execute(
            select(
                DeviceRow.device_id,
                DeviceRow.name,
                func.count(AlertRow.id).label("alert_count"),
            )
            .join(AlertRow, AlertRow.device_id == DeviceRow.device_id)
            .group_by(DeviceRow.device_id, DeviceRow.name)
            .having(func.count(AlertRow.id) > 1)
            .order_by(DeviceRow.device_id)
        ).all()

        repeated_alert_devices = [
            {
                "device_id": row[0],
                "name": row[1],
                "alert_count": int(row[2]),
            }
            for row in repeated_rows
        ]

        latest_timestamp = (
            select(
                AlertRow.device_id.label("device_id"),
                func.max(AlertRow.timestamp).label("timestamp"),
            ).group_by(AlertRow.device_id)
            .subquery()
        )

        latest_rows = self.session.execute(
            select(
                AlertRow.device_id,
                DeviceRow.name,
                AlertRow.message,
                AlertRow.timestamp,
            )
            .join(latest_timestamp,
                (AlertRow.device_id == latest_timestamp.c.device_id)
                & (AlertRow.timestamp == latest_timestamp.c.timestamp))
            .outerjoin(DeviceRow, DeviceRow.device_id == AlertRow.device_id)
            .order_by(AlertRow.timestamp.desc(), AlertRow.device_id)
        ).all()

        latest_alerts = [
            {
                "device_id": row[0],
                "name": row[1] or "Unknown device",
                "message": row[2],
                "timestamp": row[3],
            }
            for row in latest_rows
        ]

        return {
            "total_devices": int(total_devices),
            "online_devices": int(online_devices),
            "offline_devices": int(offline_devices),
            "condition_match_count": int(condition_match_count),
            "device_type_counts": device_type_counts,
            "total_alerts": int(total_alerts),
            "alert_counts_by_device": alert_counts_by_device,
            "repeated_alert_devices": repeated_alert_devices,
            "latest_alerts": latest_alerts,
        }
