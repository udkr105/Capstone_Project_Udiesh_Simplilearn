from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import JSONResponse
import structlog

from app.db.database import Base, engine
from app.db import models as _database_models
from app.routes.devices import router
from app.routes.analytics import router as analytics_router
from app.logging_config import configure_logging
from app.middleware.request_id import RequestIDMiddleware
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
app.include_router(router)
app.include_router(analytics_router)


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
