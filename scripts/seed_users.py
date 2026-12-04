import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from dotenv import load_dotenv
from sqlalchemy import select

from app.db.database import SessionLocal
from app.db.models import UserRow
from app.security import hash_password

import os

load_dotenv(PROJECT_ROOT / ".env")


def require_password(name: str) -> str:
    password = os.getenv(name)
    if not password:
        raise RuntimeError(f"Set {name} in the local ignored .env file")
    if len(password) < 12:
        raise RuntimeError(f"{name} must contain at least 12 characters")
    return password


def run_seed() -> tuple[int, int]:
    demo_users = (
        ("admin", require_password("DEMO_ADMIN_PASSWORD"), "admin"),
        ("viewer", require_password("DEMO_VIEWER_PASSWORD"), "viewer"),
    )

    inserted = 0
    skipped = 0

    with SessionLocal() as session:
        for username, password, role in demo_users:
            existing = session.scalar(
                select(UserRow).where(UserRow.username == username)
            )
            if existing is not None:
                skipped += 1
                continue

            session.add(UserRow(
                username=username,
                hashed_password=hash_password(password),
                role=role,
                is_active=True,
            ))
            inserted += 1

        session.commit()

    return inserted, skipped


if __name__ == "__main__":
    inserted, skipped = run_seed()
    print(f"Inserted users: {inserted}")
    print(f"Skipped existing users: {skipped}")
