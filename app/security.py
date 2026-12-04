from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

from app.config import JWT_ACCESS_TOKEN_MINUTES, JWT_ALGORITHM, get_jwt_secret


password_hash = PasswordHash.recommended()
DUMMY_PASSWORD_HASH = password_hash.hash("unused-dummy-password")


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed_password: str | None) -> bool:
    if not hashed_password:
        password_hash.verify(password, DUMMY_PASSWORD_HASH)
        return False

    try:
        return password_hash.verify(password, hashed_password)
    except Exception:
        password_hash.verify(password, DUMMY_PASSWORD_HASH)
        return False


def create_access_token(subject: str, role: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": subject,
        "role": role,
        "iat": now,
        "exp": now + timedelta(minutes=JWT_ACCESS_TOKEN_MINUTES),
    }
    return jwt.encode(payload, get_jwt_secret(), algorithm=JWT_ALGORITHM)


def decode_access_token(token: str) -> dict:
    return jwt.decode(
        token,
        get_jwt_secret(),
        algorithms=[JWT_ALGORITHM],
        options={"require": ["sub", "iat", "exp"]},
    )
