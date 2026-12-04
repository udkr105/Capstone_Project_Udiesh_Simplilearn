from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db.database import Base
from app.db.models import DeviceRow


def run_crud_demo() -> None:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)

    with Session(engine) as session:
        sample = DeviceRow(
            device_id="DEMO-101",
            name="Demo Switch",
            device_type="switch",
            ip_address="192.168.10.101",
            status="online",
        )
        session.add(sample)
        session.commit()
        print("Create: added DEMO-101")

        found = session.scalar(
            select(DeviceRow).where(DeviceRow.device_id == "DEMO-101")
        )
        print("Read:", found.device_id, found.status)

        found.status = "offline"
        session.commit()
        print("Update: DEMO-101 is offline")

        session.delete(found)
        session.commit()
        print("Delete: removed DEMO-101")

    engine.dispose()


if __name__ == "__main__":
    run_crud_demo()
