"""Exception handlers that render errors as RFC 7807 ``problem+json``."""

from collections.abc import Mapping
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.exceptions import AppError

PROBLEM_CONTENT_TYPE = "application/problem+json"


class ProblemFieldError(BaseModel):
    field: str
    message: str
    type: str


class ProblemDetails(BaseModel):
    type: str
    title: str
    status: int
    detail: str
    instance: str
    code: str
    errors: list[ProblemFieldError] | None = None


def problem_responses(descriptions: dict[int, str]) -> dict[int | str, dict[str, Any]]:
    schema = ProblemDetails.model_json_schema()
    # Inline the validation-field shape so the references are valid at the OpenAPI root.
    schema.pop("$defs")
    schema["properties"]["errors"] = {
        "type": "array",
        "items": ProblemFieldError.model_json_schema(),
    }
    return {
        status: {
            "description": description,
            "content": {PROBLEM_CONTENT_TYPE: {"schema": schema}},
        }
        for status, description in descriptions.items()
    }


def _problem_response(
    *,
    status_code: int,
    title: str,
    detail: str,
    code: str,
    instance: str,
    extra: Mapping[str, Any] | None = None,
) -> JSONResponse:
    body: dict[str, Any] = {
        "type": "about:blank",
        "title": title,
        "status": status_code,
        "detail": detail,
        "instance": instance,
        "code": code,
    }
    if extra:
        body.update(extra)
    return JSONResponse(
        status_code=status_code,
        content=body,
        media_type=PROBLEM_CONTENT_TYPE,
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Attach the global exception handlers to ``app``."""

    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        return _problem_response(
            status_code=exc.status_code,
            title=exc.title,
            detail=exc.detail,
            code=exc.code,
            instance=request.url.path,
            extra=exc.extra,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        errors = [
            {
                "field": ".".join(str(part) for part in error["loc"][1:]),
                "message": error["msg"],
                "type": error["type"],
            }
            for error in exc.errors()
        ]
        return _problem_response(
            status_code=422,
            title="Validation error",
            detail="The request payload is invalid.",
            code="validation_error",
            instance=request.url.path,
            extra={"errors": errors},
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        return _problem_response(
            status_code=exc.status_code,
            title=str(exc.detail),
            detail=str(exc.detail),
            code="http_error",
            instance=request.url.path,
            extra={"headers": dict(exc.headers or {})},
        )
