from datetime import datetime, timezone

try:
    from datetime import UTC
except ImportError:
    UTC = timezone.utc

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enums import BookingStatus
from app.schemas.common import MoneyOut


class BookingCreate(BaseModel):
    """Book one test at one centre. The centre must offer the test; the price is locked at creation."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {"centre_id": 1, "test_id": 2, "appointment_datetime": "2027-01-15T09:30:00Z"}
        }
    )

    centre_id: int = Field(description="Centre to visit. See `GET /centres`.", examples=[1])
    test_id: int = Field(description="Test to take. Must be offered by the centre.", examples=[2])
    appointment_datetime: datetime = Field(
        description="Must be strictly in the future. Naive values are read as UTC; stored in UTC.",
        examples=["2027-01-15T09:30:00Z"],
    )

    @field_validator("appointment_datetime")
    @classmethod
    def must_be_in_future(cls, value: datetime) -> datetime:
        if value.tzinfo is None:  # naive values are interpreted as UTC
            value = value.replace(tzinfo=UTC)
        if value <= datetime.now(UTC):
            raise ValueError("must be strictly in the future")
        return value.astimezone(UTC)


class BookingRead(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": 7,
                "user_id": 3,
                "centre_id": 1,
                "test_id": 2,
                "appointment_datetime": "2027-01-15T09:30:00Z",
                "amount": 750.0,
                "status": "PENDING",
                "created_at": "2026-12-07T09:30:00Z",
                "updated_at": "2026-12-07T09:30:00Z",
            }
        },
    )

    id: int
    user_id: int = Field(description="Owner of the booking.")
    centre_id: int
    test_id: int
    appointment_datetime: datetime
    amount: MoneyOut = Field(description="Price in INR locked when the booking was created.")
    status: BookingStatus = Field(
        description="`PENDING` -> `CONFIRMED` (payment succeeded) or `FAILED`. "
        "`PENDING` / `CONFIRMED` can be `CANCELLED`."
    )
    created_at: datetime
    updated_at: datetime
