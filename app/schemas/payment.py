from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import BookingStatus, PaymentStatus, WebhookOutcome
from app.schemas.common import MoneyIn, MoneyOut


class SimulationMode(StrEnum):
    SUCCESS = "success"
    FAILED = "failed"
    RANDOM = "random"


class PaymentCreate(BaseModel):
    model_config = ConfigDict(json_schema_extra={"example": {"booking_id": 7}})

    booking_id: int = Field(description="A PENDING booking you own.", examples=[7])


class PaymentRead(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": 5,
                "booking_id": 7,
                "transaction_id": "txn_9f1c2a7b4d3e",
                "amount": 750.0,
                "status": "SUCCESS",
                "created_at": "2026-12-07T09:31:00Z",
            }
        },
    )

    id: int
    booking_id: int
    transaction_id: str = Field(description="Gateway transaction reference; correlates the webhook callback.")
    amount: MoneyOut = Field(description="Amount charged in INR (equals the booking amount).")
    status: PaymentStatus
    created_at: datetime


class WebhookPayload(BaseModel):
    """Payment-provider callback. `signature` is `HMAC-SHA256(secret, "event_id|booking_id|transaction_id|status|amount")`."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "event_id": "evt_1Pq8xYz",
                "booking_id": 7,
                "transaction_id": "txn_9f1c2a7b4d3e",
                "status": "SUCCESS",
                "amount": 750.0,
                "signature": "3c1d...hex-hmac-sha256...9ab2",
            }
        }
    )

    event_id: str = Field(
        min_length=1,
        max_length=128,
        description="Provider-unique event id. This is the **idempotency key**: replays are no-ops.",
    )
    booking_id: int
    transaction_id: str = Field(min_length=1, max_length=64)
    status: PaymentStatus
    amount: MoneyIn = Field(description="Must equal the booking amount.")
    signature: str = Field(min_length=1, description="Hex HMAC-SHA256 of the canonical string.")


class WebhookResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "status": "processed",
                "event_id": "evt_1Pq8xYz",
                "booking_id": 7,
                "booking_status": "CONFIRMED",
                "outcome": "APPLIED",
            }
        }
    )

    status: str = Field(description='`processed` on first delivery, `already_processed` on a replay.')
    event_id: str
    booking_id: int
    booking_status: BookingStatus = Field(description="State of the booking after handling the event.")
    outcome: WebhookOutcome | None = Field(
        default=None,
        description="`APPLIED` changed the booking; `IGNORED` was valid but rejected by the state-machine guard.",
    )
