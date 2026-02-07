"""
Logging middleware for FastAPI.

Logs all incoming requests and outgoing responses.
"""

import logging
import time
from typing import Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)


class LoggingMiddleware(BaseHTTPMiddleware):
    """
    Middleware for logging HTTP requests and responses.

    Logs request details, response status, and execution time.
    """

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        Process request and log details.

        Args:
            request: Incoming request
            call_next: Next middleware/handler

        Returns:
            Response from handler
        """
        # Log request
        start_time = time.time()
        method = request.method
        url = str(request.url)
        client = request.client.host if request.client else "unknown"

        logger.info(f"Request: {method} {url} from {client}")

        try:
            # Process request
            response = await call_next(request)

            # Log response
            execution_time = time.time() - start_time
            status_code = response.status_code

            logger.info(
                f"Response: {method} {url} - {status_code} ({execution_time:.3f}s)"
            )

            return response

        except Exception as e:
            execution_time = time.time() - start_time
            logger.error(
                f"Error: {method} {url} - {str(e)} ({execution_time:.3f}s)",
                exc_info=True,
            )
            raise
