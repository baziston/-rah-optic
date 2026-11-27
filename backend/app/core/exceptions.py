"""Uniform error handling.

Goals:
* The client always receives a JSON body with a `detail` string.
* Internal exception messages, SQL and stack traces never reach the client.
* Everything unexpected is logged with a traceback.
"""

import logging

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

logger = logging.getLogger("rah_optic")

GENERIC_ERROR_MESSAGE = "خطای داخلی سرور رخ داد. لطفاً بعداً دوباره تلاش کنید."
DATABASE_CONFLICT_MESSAGE = "این عملیات با داده‌های موجود در تعارض است."
VALIDATION_ERROR_MESSAGE = "داده‌های ورودی نامعتبر است."


async def http_exception_handler(
    request: Request,
    exc: HTTPException,
) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
        headers=getattr(exc, "headers", None),
    )


async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "detail": VALIDATION_ERROR_MESSAGE,
            "errors": jsonable_encoder(
                [
                    {
                        "field": ".".join(str(part) for part in error.get("loc", ())),
                        "message": error.get("msg", ""),
                        "type": error.get("type", ""),
                    }
                    for error in exc.errors()
                ]
            ),
        },
    )


async def integrity_error_handler(
    request: Request,
    exc: IntegrityError,
) -> JSONResponse:
    logger.warning(
        "Database integrity error on %s %s: %s",
        request.method,
        request.url.path,
        exc.orig,
    )

    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={"detail": DATABASE_CONFLICT_MESSAGE},
    )


async def unhandled_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    logger.exception(
        "Unhandled error on %s %s",
        request.method,
        request.url.path,
    )

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": GENERIC_ERROR_MESSAGE},
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(IntegrityError, integrity_error_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)
