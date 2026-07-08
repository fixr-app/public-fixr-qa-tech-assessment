"""Single place where domain exceptions and DRF exceptions become the
{error_code, detail} HTTP contract. This is the ONLY layer aware of HTTP."""
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

from ticketing.exceptions import DomainError


def domain_exception_handler(exc, context):
    if isinstance(exc, DomainError):
        return Response(
            {"error_code": exc.error_code, "detail": exc.detail},
            status=exc.status_code,
        )

    response = drf_exception_handler(exc, context)
    if response is None:
        return None

    # Normalize DRF's native error payloads into our contract.
    detail = response.data
    if isinstance(detail, dict) and "detail" in detail and len(detail) == 1:
        detail = detail["detail"]
    response.data = {
        "error_code": _drf_error_code(response.status_code),
        "detail": detail,
    }
    return response


def _drf_error_code(status_code: int) -> str:
    return {
        400: "invalid_request",
        404: "not_found",
        405: "method_not_allowed",
    }.get(status_code, "error")
