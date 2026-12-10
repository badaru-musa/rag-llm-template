from typing import Callable
from fastapi import Request, Response, HTTPException
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from app.exceptions import (
    RAGLLMTemplateError,
    ConfigurationError,
    LLMServiceError,
    EmbeddingServiceError,
    VectorStoreError,
    DocumentProcessingError,
)
from app.logger import logger


# HTTP status code for each application error class. The exception handlers in
# app/main.py use the same codes. Change both places together.
STATUS_CODES = (
    (ConfigurationError, 500),
    (LLMServiceError, 503),
    (EmbeddingServiceError, 503),
    (VectorStoreError, 503),
    (DocumentProcessingError, 422),
)


def status_code_for(exc: RAGLLMTemplateError) -> int:
    """Return the HTTP status code for an application error"""
    for error_class, status_code in STATUS_CODES:
        if isinstance(exc, error_class):
            return status_code
    return 500


class ErrorHandlerMiddleware(BaseHTTPMiddleware):
    """Middleware for handling exceptions and errors"""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        try:
            response = await call_next(request)
            return response
            
        except RAGLLMTemplateError as exc:
            # Handle custom RAG exceptions
            status_code = status_code_for(exc)
            logger.error(
                f"RAG Exception occurred",
                extra={
                    "request_id": getattr(request.state, "request_id", None),
                    "exception_type": type(exc).__name__,
                    "message": exc.message,
                    "details": exc.details,
                    "status_code": status_code,
                }
            )
            
            return JSONResponse(
                status_code=status_code,
                content={
                    "message": exc.message,
                    "details": exc.details,
                    "request_id": getattr(request.state, "request_id", None),
                }
            )
            
        except HTTPException as exc:
            # Handle FastAPI HTTP exceptions
            logger.warning(
                f"HTTP Exception occurred",
                extra={
                    "request_id": getattr(request.state, "request_id", None),
                    "status_code": exc.status_code,
                    "detail": exc.detail,
                }
            )
            
            return JSONResponse(
                status_code=exc.status_code,
                content={
                    "message": exc.detail,
                    "request_id": getattr(request.state, "request_id", None),
                }
            )
            
        except Exception as exc:
            # Handle unexpected exceptions
            logger.error(
                f"Unexpected exception occurred",
                extra={
                    "request_id": getattr(request.state, "request_id", None),
                    "exception_type": type(exc).__name__,
                    "error": str(exc),
                },
                exc_info=True
            )
            
            return JSONResponse(
                status_code=500,
                content={
                    "message": "Internal server error",
                    "request_id": getattr(request.state, "request_id", None),
                }
            )
