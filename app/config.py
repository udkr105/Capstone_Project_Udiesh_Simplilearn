import os
import secrets

from dotenv import load_dotenv

load_dotenv()

_generated_jwt_secret: str | None = None

JWT_ALGORITHM = "HS256"
JWT_ACCESS_TOKEN_MINUTES = 30
CORS_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]


def get_jwt_secret() -> str:
    global _generated_jwt_secret

    secret = os.getenv("JWT_SECRET_KEY")
    if secret:
        if len(secret) < 32:
            raise RuntimeError("JWT_SECRET_KEY must be at least 32 characters")
        return secret

    if _generated_jwt_secret is None:
        _generated_jwt_secret = secrets.token_urlsafe(48)
    return _generated_jwt_secret
