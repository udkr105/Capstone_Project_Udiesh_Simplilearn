from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from app.db.database import Base
from app.db.models import UserRow
from app.schemas import UserResponse


@pytest.fixture
def user_session(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'users.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)

    with session_factory() as session:
        yield session

    engine.dispose()


def test_username_is_unique(user_session):
    user_session.add_all([
        UserRow(
            username="admin",
            hashed_password="hashed-one",
            role="admin",
            is_active=True,
            created_at=datetime.now(timezone.utc),
        ),
        UserRow(
            username="admin",
            hashed_password="hashed-two",
            role="viewer",
            is_active=True,
            created_at=datetime.now(timezone.utc),
        ),
    ])

    with pytest.raises(IntegrityError):
        user_session.commit()


def test_role_constraint(user_session):
    user_session.add(UserRow(
        username="invalid-role",
        hashed_password="hashed",
        role="owner",
        is_active=True,
        created_at=datetime.now(timezone.utc),
    ))

    with pytest.raises(IntegrityError):
        user_session.commit()


def test_user_response_excludes_password_hash(user_session):
    user = UserRow(
        username="viewer",
        hashed_password="must-not-serialize",
        role="viewer",
        is_active=True,
        created_at=datetime.now(timezone.utc),
    )
    user_session.add(user)
    user_session.commit()

    response = UserResponse.model_validate(user)

    assert response.model_dump() == {
        "id": user.id,
        "username": "viewer",
        "role": "viewer",
        "is_active": True,
        "created_at": user.created_at,
    }
