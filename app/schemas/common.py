from decimal import Decimal
from typing import Annotated, Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer

T = TypeVar("T")

# Money is Decimal internally (no float rounding), rendered as a JSON number.
_to_float = PlainSerializer(lambda v: float(v), return_type=float, when_used="json")
MoneyOut = Annotated[Decimal, _to_float]
MoneyIn = Annotated[Decimal, Field(gt=0, max_digits=10, decimal_places=2), _to_float]


class Page(BaseModel, Generic[T]):
    """Offset-paginated list envelope used by every list endpoint."""

    items: list[T] = Field(description="The records on this page.")
    total: int = Field(description="Total records matching the filters (across all pages).", examples=[42])
    limit: int = Field(description="Page size that was applied.", examples=[20])
    offset: int = Field(description="Number of records skipped.", examples=[0])


class FieldError(BaseModel):
    field: str = Field(description="Dotted path of the offending field.", examples=["appointment_datetime"])
    message: str = Field(description="Why the value was rejected.", examples=["must be strictly in the future"])


class ErrorBody(BaseModel):
    code: str = Field(
        description="Stable machine-readable error code.",
        examples=["validation_error"],
    )
    message: str = Field(description="Human-readable summary.", examples=["Booking not found"])
    request_id: str | None = Field(
        default=None,
        description="Correlation id, also returned in the `X-Request-ID` response header. Quote it in bug reports.",
        examples=["3f2b9c1e7a6d4e0f8b5a1c2d3e4f5a6b"],
    )
    details: list[FieldError] | Any | None = Field(
        default=None, description="Per-field problems (validation errors only)."
    )


class ErrorResponse(BaseModel):
    """Uniform error envelope returned by every non-2xx response."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "error": {
                    "code": "not_found",
                    "message": "Booking not found",
                    "request_id": "3f2b9c1e7a6d4e0f8b5a1c2d3e4f5a6b",
                }
            }
        }
    )

    error: ErrorBody
