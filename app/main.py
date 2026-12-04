from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import structlog

from app.db.database import Base, engine
from app.db import models as _database_models
from app.routes.devices import router
from app.routes.analytics import router as analytics_router
from app.routes.auth import router as auth_router
from app.logging_config import configure_logging
from app.middleware.request_id import RequestIDMiddleware
from app.config import CORS_ORIGINS
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
)

configure_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="NetPulse", lifespan=lifespan)
app.add_middleware(RequestIDMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
)
app.include_router(auth_router)
app.include_router(router)
app.include_router(analytics_router)


@app.middleware("http")
async def security_headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


@app.exception_handler(DeviceAlreadyExistsError)
async def device_already_exists_handler(request, exc):
    structlog.get_logger("netpulse.error").warning(
        "domain_error",
        error_type="DeviceAlreadyExistsError",
        device_id=getattr(exc, "device_id", None),
    )
    return JSONResponse(status_code=409, content={"detail": str(exc)})


@app.exception_handler(DeviceNotFoundError)
async def device_not_found_handler(request, exc):
    structlog.get_logger("netpulse.error").warning(
        "domain_error",
        error_type="DeviceNotFoundError",
        device_id=getattr(exc, "device_id", None),
    )
    return JSONResponse(status_code=404, content={"detail": str(exc)})
