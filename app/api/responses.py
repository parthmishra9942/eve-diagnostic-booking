"""Reusable OpenAPI `responses=` blocks so every endpoint documents its error contract."""
from typing import Any

from app.schemas.common import ErrorResponse


def _err(description: str, code: str, message: str) -> dict[str, Any]:
    return {
        "model": ErrorResponse,
        "description": description,
        "content": {
            "application/json": {
                "example": {"error": {"code": code, "message": message, "request_id": "3f2b9c1e7a6d4e0f8b5a1c2d3e4f5a6b"}}
            }
        },
    }


UNAUTHORIZED = {401: _err("Missing, invalid or expired bearer token.", "unauthorized", "Not authenticated")}
FORBIDDEN = {403: _err("Authenticated but not allowed.", "forbidden", "Staff or admin privileges are required")}
NOT_FOUND = {404: _err("Resource does not exist.", "not_found", "Booking not found")}
CONFLICT = {409: _err("Conflicts with the current state.", "conflict", "Booking cannot be cancelled in state FAILED")}
VALIDATION = {
    422: {
        "model": ErrorResponse,
        "description": "Request failed validation. `details` lists each offending field.",
        "content": {
            "application/json": {
                "example": {
                    "error": {
                        "code": "validation_error",
                        "message": "appointment_datetime: must be strictly in the future",
                        "request_id": "3f2b9c1e7a6d4e0f8b5a1c2d3e4f5a6b",
                        "details": [{"field": "appointment_datetime", "message": "must be strictly in the future"}],
                    }
                }
            }
        },
    }
}
RATE_LIMITED = {429: _err("Too many requests - slow down.", "rate_limited", "Rate limit exceeded: 10 per 1 minute")}

# Convenience bundles
AUTHED = {**UNAUTHORIZED, **VALIDATION}
STAFF_ONLY = {**UNAUTHORIZED, **FORBIDDEN, **VALIDATION}
