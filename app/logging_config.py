import logging
import sys

import structlog


_SENSITIVE_FIELDS = {"password", "token", "api_key", "authorization", "secret"}


def redact_sensitive_fields(logger, method_name, event_dict):
    for key, value in list(event_dict.items()):
        if key.lower() in _SENSITIVE_FIELDS:
            event_dict[key] = "***"
    return event_dict


def configure_logging() -> None:
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=logging.INFO,
    )

    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            redact_sensitive_fields,
            structlog.processors.JSONRenderer(),
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )
