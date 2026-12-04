import json
import subprocess
import sys

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.db.database import Base, get_session
from app.db.models import AlertRow, UserRow
from app.logging_config import redact_sensitive_fields
from app.main import app
from app.security import create_access_token, hash_password


def test_supplied_request_id_is_returned():
    with TestClient(app) as client:
        response = client.get("/health", headers={"X-Request-ID": "lab-trace-test"})

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "lab-trace-test"


def test_invalid_request_id_is_replaced():
    with TestClient(app) as client:
        response = client.get("/health", headers={"X-Request-ID": "bad value!"})

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] != "bad value!"
    assert len(response.headers["X-Request-ID"]) == 32


def test_generated_request_id_is_returned():
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.headers["X-Request-ID"]


def test_request_completed_is_rendered_as_json():
    script = (
        "from app.main import app; "
        "from fastapi.testclient import TestClient; "
        "c=TestClient(app); "
        "r=c.get('/health', headers={'X-Request-ID':'lab-trace-json'})"
    )
    completed = subprocess.run(
        [sys.executable, "-c", script],
        check=True,
        capture_output=True,
        text=True,
    )

    completion = None
    for line in (completed.stdout + completed.stderr).splitlines():
        if not line.strip().startswith("{"):
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            continue
        if record.get("event") == "request_completed":
            completion = record
            break

    assert completion is not None
    assert completion["request_id"] == "lab-trace-json"
    assert completion["status_code"] == 200
    assert "timestamp" in completion


def test_redaction_masks_sensitive_fields():
    event = redact_sensitive_fields(
        None,
        "info",
        {
            "event": "fake_secret",
            "device_id": "RTR-TEST",
            "token": "DEMO-DO-NOT-USE",
            "authorization": "DEMO-BEARER",
        },
    )

    rendered = str(event)
    assert "DEMO-DO-NOT-USE" not in rendered
    assert "DEMO-BEARER" not in rendered
    assert event["token"] == "***"
    assert event["device_id"] == "RTR-TEST"


def test_isolated_sqlite_request_workflow(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'trace.db'}",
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
            registered = client.post(
                "/devices",
                json={
                    "device_id": "RTR-TEST",
                    "name": "Trace Router",
                    "device_type": "router",
                    "ip_address": "192.168.10.99",
                    "status": "online",
                },
                headers={
                    "X-Request-ID": "lab-trace-test",
                    "Authorization": f"Bearer {token}",
                },
            )
            assert registered.status_code == 201

            changed = client.patch(
                "/devices/RTR-TEST/status",
                json={"status": "offline"},
                headers={
                    "X-Request-ID": "lab-trace-test",
                    "Authorization": f"Bearer {token}",
                },
            )
            assert changed.status_code == 200

            repeated = client.patch(
                "/devices/RTR-TEST/status",
                json={"status": "offline"},
                headers={
                    "X-Request-ID": "lab-trace-test",
                    "Authorization": f"Bearer {token}",
                },
            )
            assert repeated.status_code == 200

        with session_factory() as session:
            alerts = session.scalars(select(AlertRow)).all()
            assert len(alerts) == 1
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_missing_device_returns_safe_404(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'missing.db'}",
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
                username="viewer",
                hashed_password=hash_password("ViewerPassword123"),
                role="viewer",
                is_active=True,
            ))
            setup_session.commit()
        token = create_access_token("viewer", "viewer")

        with TestClient(app) as client:
            response = client.get(
                "/devices/unknown-404",
                headers={
                    "X-Request-ID": "lab-trace-301",
                    "Authorization": f"Bearer {token}",
                },
            )

        assert response.status_code == 404
        assert response.headers["X-Request-ID"] == "lab-trace-301"
        assert response.json()["detail"] == "Device 'unknown-404' not found"
    finally:
        app.dependency_overrides.clear()
        engine.dispose()
