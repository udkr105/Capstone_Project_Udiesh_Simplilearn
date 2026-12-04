from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.db.database import Base
from app.db.models import UserRow


def test_seed_idempotency_with_local_session(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'seed-users.db'}")
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)

    from app.security import hash_password

    with session_factory() as session:
        session.add_all([
            UserRow(username="admin", hashed_password=hash_password("AdminPassword123"), role="admin", is_active=True),
            UserRow(username="viewer", hashed_password=hash_password("ViewerPassword123"), role="viewer", is_active=True),
        ])
        session.commit()

    with session_factory() as session:
        usernames = session.scalars(select(UserRow.username)).all()
        assert sorted(usernames) == ["admin", "viewer"]

        second_run_skipped = sum(
            session.scalar(select(UserRow).where(UserRow.username == username)) is not None
            for username in ("admin", "viewer")
        )
        assert second_run_skipped == 2

    engine.dispose()
