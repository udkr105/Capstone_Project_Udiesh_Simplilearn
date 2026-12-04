from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.db.database import Base, get_session
from app.db.models import AlertRow, DeviceRow, UserRow
from app.main import app
from app.security import create_access_token, hash_password
from app.repositories.analytics_repository import DeviceAnalyticsRepository


@pytest.fixture
def analytics_db(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'analytics.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)

    with session_factory() as session:
        yield session

    engine.dispose()


def test_empty_analytics(analytics_db):
    result = DeviceAnalyticsRepository(analytics_db).get_analytics()

    assert result["total_devices"] == 0
    assert result["online_devices"] == 0
    assert result["offline_devices"] == 0
    assert result["condition_match_count"] == 0
    assert result["device_type_counts"] == []
    assert result["total_alerts"] == 0
    assert result["alert_counts_by_device"] == []
    assert result["repeated_alert_devices"] == []
    assert result["latest_alerts"] == []


def test_grouped_totals_join_and_latest_alert(analytics_db):
    analytics_db.add_all([
        DeviceRow(device_id="RTR-101", name="Router One", device_type="router", ip_address="192.168.1.1", status="online"),
        DeviceRow(device_id="SW-102", name="Switch One", device_type="switch", ip_address="192.168.1.2", status="offline"),
        DeviceRow(device_id="SRV-103", name="Server One", device_type="server", ip_address="192.168.1.3", status="online"),
    ])
    analytics_db.flush()
    analytics_db.add_all([
        AlertRow(device_id="RTR-101", message="first", timestamp=datetime(2026, 12, 1, tzinfo=timezone.utc)),
        AlertRow(device_id="RTR-101", message="latest", timestamp=datetime(2026, 12, 3, tzinfo=timezone.utc)),
    ])
    analytics_db.commit()

    result = DeviceAnalyticsRepository(analytics_db).get_analytics()

    assert result["total_devices"] == 3
    assert result["online_devices"] == 2
    assert result["offline_devices"] == 1
    assert result["condition_match_count"] == 1
    assert result["total_alerts"] == 2

    counts = {item["device_type"]: item for item in result["device_type_counts"]}
    assert counts["router"] == {"device_type": "router", "online": 1, "offline": 0, "total": 1}
    assert counts["switch"] == {"device_type": "switch", "online": 0, "offline": 1, "total": 1}

    assert result["alert_counts_by_device"] == [
        {"device_id": "RTR-101", "name": "Router One", "alert_count": 2},
        {"device_id": "SRV-103", "name": "Server One", "alert_count": 0},
        {"device_id": "SW-102", "name": "Switch One", "alert_count": 0},
    ]
    assert [item["device_id"] for item in result["repeated_alert_devices"]] == ["RTR-101"]
    assert result["latest_alerts"][0]["device_id"] == "RTR-101"
    assert result["latest_alerts"][0]["message"] == "latest"


def test_demo_repeated_alert_is_grouped_by_having(analytics_db):
    analytics_db.add_all([
        DeviceRow(device_id="RTR-DEMO", name="Demo Router", device_type="router", ip_address="192.168.7.1", status="offline"),
        AlertRow(device_id="RTR-DEMO", message="[DEMO-7] First", timestamp=datetime(2026, 12, 4, 6, 10, tzinfo=timezone.utc)),
        AlertRow(device_id="RTR-DEMO", message="[DEMO-7] Second", timestamp=datetime(2026, 12, 4, 6, 20, tzinfo=timezone.utc)),
    ])
    analytics_db.commit()

    result = DeviceAnalyticsRepository(analytics_db).get_analytics()

    assert result["total_alerts"] == 2
    assert result["repeated_alert_devices"] == [
        {"device_id": "RTR-DEMO", "name": "Demo Router", "alert_count": 2}
    ]


def test_sqlite_explain_query_plan(analytics_db):
    plan = analytics_db.execute(
        text("EXPLAIN QUERY PLAN SELECT alert_count.device_id FROM (SELECT device_id, COUNT(*) AS alert_count FROM alerts GROUP BY device_id HAVING COUNT(*) > 1) AS alert_count")
    ).fetchall()

    assert plan


def test_analytics_endpoint_uses_temporary_session(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'endpoint.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)

    def override_get_session():
        session = session_factory()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    app.dependency_overrides[get_session] = override_get_session
    try:
        with session_factory() as setup_session:
            setup_session.add(UserRow(
                username="admin",
                hashed_password=hash_password("AdminPassword123"),
                role="admin",
                is_active=True,
            ))
            setup_session.commit()

        token = create_access_token("admin", "admin")
        with TestClient(app) as client:
            response = client.get(
                "/analytics/devices",
                headers={
                    "X-Request-ID": "analytics-test",
                    "Authorization": f"Bearer {token}",
                },
            )

        assert response.status_code == 200
        assert response.headers["X-Request-ID"] == "analytics-test"
        assert response.json()["total_devices"] == 0
    finally:
        app.dependency_overrides.clear()
        engine.dispose()
