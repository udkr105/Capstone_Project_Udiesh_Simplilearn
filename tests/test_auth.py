from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import JWT_ALGORITHM, get_jwt_secret
from app.db.database import Base, get_session
from app.db.models import UserRow
from app.main import app
from app.security import hash_password


@pytest.fixture
def auth_client(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'auth.db'}",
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

    with session_factory() as session:
        session.add_all([
            UserRow(
                username="admin",
                hashed_password=hash_password("AdminPassword123"),
                role="admin",
                is_active=True,
            ),
            UserRow(
                username="viewer",
                hashed_password=hash_password("ViewerPassword123"),
                role="viewer",
                is_active=True,
            ),
            UserRow(
                username="inactive",
                hashed_password=hash_password("InactivePassword123"),
                role="viewer",
                is_active=False,
            ),
        ])
        session.commit()

    app.dependency_overrides[get_session] = override_get_session
    with TestClient(app) as client:
        yield client

    app.dependency_overrides.clear()
    engine.dispose()


def login(client: TestClient, username: str, password: str):
    return client.post("/auth/login", json={"username": username, "password": password})


def bearer(token: str):
    return {"Authorization": f"Bearer {token}"}


def test_valid_admin_and_viewer_login(auth_client):
    admin = login(auth_client, "admin", "AdminPassword123")
    viewer = login(auth_client, "viewer", "ViewerPassword123")

    assert admin.status_code == 200
    assert viewer.status_code == 200

    admin_profile = auth_client.get("/auth/me", headers=bearer(admin.json()["access_token"]))
    assert admin_profile.status_code == 200
    assert admin_profile.json()["role"] == "admin"


def test_invalid_login_and_inactive_user(auth_client):
    invalid = login(auth_client, "missing", "WrongPassword123")
    inactive = login(auth_client, "inactive", "InactivePassword123")

    assert invalid.status_code == 401
    assert inactive.status_code == 401
    assert invalid.headers["WWW-Authenticate"] == "Bearer"


def test_missing_and_tampered_tokens(auth_client):
    missing = auth_client.get("/devices")
    tampered = auth_client.get("/devices", headers=bearer("not.a.valid.token"))

    assert missing.status_code == 401
    assert tampered.status_code == 401
    assert missing.headers["WWW-Authenticate"] == "Bearer"


def test_expired_token(auth_client):
    now = datetime.now(timezone.utc)
    expired = jwt.encode(
        {"sub": "viewer", "role": "viewer", "iat": now - timedelta(minutes=31), "exp": now - timedelta(minutes=1)},
        get_jwt_secret(),
        algorithm=JWT_ALGORITHM,
    )

    response = auth_client.get("/devices", headers=bearer(expired))
    assert response.status_code == 401


def test_admin_write_and_viewer_write_restriction(auth_client):
    admin_login = login(auth_client, "admin", "AdminPassword123")
    viewer_login = login(auth_client, "viewer", "ViewerPassword123")

    device = {
        "device_id": "AUTH-101",
        "name": "Auth Test Device",
        "device_type": "router",
        "ip_address": "192.168.99.101",
        "status": "online",
    }

    viewer_response = auth_client.post(
        "/devices",
        json=device,
        headers=bearer(viewer_login.json()["access_token"]),
    )
    admin_response = auth_client.post(
        "/devices",
        json=device,
        headers=bearer(admin_login.json()["access_token"]),
    )

    assert viewer_response.status_code == 403
    assert admin_response.status_code == 201


def test_security_headers_and_cors(auth_client):
    health = auth_client.get("/health")
    preflight = auth_client.options(
        "/auth/login",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type,authorization",
        },
    )

    assert health.headers["X-Content-Type-Options"] == "nosniff"
    assert health.headers["X-Frame-Options"] == "DENY"
    assert health.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert preflight.headers["Access-Control-Allow-Origin"] == "http://localhost:5173"
