import sys
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from sqlalchemy import select

from app.db.database import SessionLocal
from app.db.models import AlertRow, DeviceRow


DEMO_ALERTS = [
    ("RTR-106", "[DEMO-7] First repeated router alert", datetime(2026, 12, 4, 6, 10, tzinfo=timezone.utc)),
    ("RTR-106", "[DEMO-7] Latest repeated router alert", datetime(2026, 12, 4, 6, 20, tzinfo=timezone.utc)),
    ("RTR-401", "[DEMO-7] Switch-on-rack alert", datetime(2026, 12, 4, 6, 15, tzinfo=timezone.utc)),
    ("RTR-101", "[DEMO-7] Router maintenance alert", datetime(2026, 12, 4, 6, 5, tzinfo=timezone.utc)),
]


def run_seed() -> tuple[int, int]:
    inserted = 0
    skipped = 0

    with SessionLocal() as session:
        for device_id, message, timestamp in DEMO_ALERTS:
            device = session.scalar(
                select(DeviceRow).where(DeviceRow.device_id == device_id)
            )
            if device is None:
                skipped += 1
                continue

            existing = session.scalar(
                select(AlertRow).where(
                    AlertRow.device_id == device_id,
                    AlertRow.message == message,
                    AlertRow.timestamp == timestamp,
                )
            )
            if existing is not None:
                skipped += 1
                continue

            session.add(AlertRow(device_id=device_id, message=message, timestamp=timestamp))
            inserted += 1

        session.commit()

    return inserted, skipped


def cleanup_demo_alerts() -> int:
    with SessionLocal() as session:
        rows = session.scalars(
            select(AlertRow).where(AlertRow.message.like("[DEMO-7]%"))
        ).all()
        for row in rows:
            session.delete(row)
        session.commit()
        return len(rows)


if __name__ == "__main__":
    inserted, skipped = run_seed()
    print(f"Inserted demo alerts: {inserted}")
    print(f"Skipped existing/missing: {skipped}")
