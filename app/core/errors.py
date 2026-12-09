"""Custom error + global handler. Response e kokhono stack trace/raw DB error jabe na."""
import logging
from typing import Optional

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import HTTPException as StarletteHTTPException

log = logging.getLogger("app")


class AppError(Exception):
    status_code = 500
    code = "internal_error"
    message = "Something went wrong"

    def __init__(self, message: Optional[str] = None):
        self.message = message or self.message
        super().__init__(self.message)


class NotFoundError(AppError):
    status_code, code, message = 404, "not_found", "Resource not found"


class ConflictError(AppError):
    status_code, code, message = 409, "conflict", "Resource already exists"


class UnauthorizedError(AppError):
    status_code, code, message = 401, "unauthorized", "Not authenticated"


class ForbiddenError(AppError):
    status_code, code, message = 403, "forbidden", "You do not have permission to do this"


class RateLimitError(AppError):
    status_code, code, message = 429, "rate_limited", "Too many requests, please wait a moment"


class UpstreamError(AppError):
    status_code, code, message = 502, "upstream_error", "The AI service is unavailable right now"


def _body(code: str, message: str, details=None) -> dict:
    err = {"code": code, "message": message}
    if details:
        err["details"] = details
    return {"error": err}


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def app_error(_: Request, exc: AppError):
        headers = {"WWW-Authenticate": "Bearer"} if exc.status_code == 401 else None
        return JSONResponse(_body(exc.code, exc.message), status_code=exc.status_code, headers=headers)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, exc: RequestValidationError):
        details = [{"field": ".".join(str(p) for p in e["loc"]), "message": e["msg"]} for e in exc.errors()]
        return JSONResponse(_body("validation_error", "Invalid input", details), status_code=422)

    @app.exception_handler(StarletteHTTPException)
    async def http_error(_: Request, exc: StarletteHTTPException):
        code = {404: "not_found", 405: "method_not_allowed", 401: "unauthorized", 403: "forbidden"}.get(
            exc.status_code, "http_error")
        return JSONResponse(_body(code, str(exc.detail)), status_code=exc.status_code, headers=exc.headers)

    @app.exception_handler(IntegrityError)
    async def integrity_error(_: Request, exc: IntegrityError):
        log.warning("integrity error: %s", exc.orig)          # log e thakbe, response e jabe na
        return JSONResponse(_body("conflict", "Resource already exists or violates a constraint"), status_code=409)

    @app.exception_handler(Exception)
    async def unhandled(_: Request, exc: Exception):
        log.exception("unhandled error")
        return JSONResponse(_body("internal_error", "Internal server error"), status_code=500)
