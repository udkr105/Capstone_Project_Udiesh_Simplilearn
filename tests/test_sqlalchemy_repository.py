import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.db.database import Base
from app.db.models import AlertRow, DeviceRow
from app.models import DeviceCreate, StatusUpdate
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)


@pytest.fixture
def db_session(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'test.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)

    with session_factory() as session:
        yield session

    engine.dispose()


def make_device(device_id="RTR-101", status="online", device_type="router"):
    return DeviceCreate(
        device_id=device_id,
        name="Branch Router",
        device_type=device_type,
        ip_address="192.168.10.1",
        status=status,
    )


def test_create_read_update_and_summary(db_session):
    service = DeviceService(SQLAlchemyDeviceRepository(db_session))
    service.register(make_device())

    assert service.get("RTR-101")["status"] == "online"

    updated = service.update_status("RTR-101", StatusUpdate(status="offline"))

    assert updated["status"] == "offline"
    assert service.get_device_summary()["total_devices"] == 1


def test_duplicate_and_missing_domain_errors(db_session):
    service = DeviceService(SQLAlchemyDeviceRepository(db_session))
    service.register(make_device())

    with pytest.raises(DeviceAlreadyExistsError):
        service.register(make_device())

    with pytest.raises(DeviceNotFoundError):
        service.get("UNKNOWN")


def test_one_offline_alert_and_no_duplicate(db_session):
    repository = SQLAlchemyDeviceRepository(db_session)
    service = DeviceService(repository)
    service.register(make_device())

    service.update_status("RTR-101", StatusUpdate(status="offline"))
    service.update_status("RTR-101", StatusUpdate(status="offline"))

    assert len(repository.list_alerts()) == 1


def test_persistence_across_sessions(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'persist.db'}")
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)

    with session_factory() as first_session:
        service = DeviceService(SQLAlchemyDeviceRepository(first_session))
        service.register(make_device())
        first_session.commit()

    with session_factory() as second_session:
        service = DeviceService(SQLAlchemyDeviceRepository(second_session))
        assert service.get("RTR-101") is not None

    engine.dispose()


def test_rolls_back_status_and_alert_together(db_session):
    repository = SQLAlchemyDeviceRepository(db_session)
    service = DeviceService(repository)
    service.register(make_device())
    db_session.commit()

    service.update_status("RTR-101", StatusUpdate(status="offline"))

    db_session.rollback()

    persisted_device = db_session.scalar(
        select(DeviceRow).where(DeviceRow.device_id == "RTR-101")
    )
    persisted_alert = db_session.scalar(select(AlertRow))

    assert persisted_device.status == "online"
    assert persisted_alert is None
