from fastapi import APIRouter

from app.api.deps import DbSession
from app.api.responses import CONFLICT, NOT_FOUND, UNAUTHORIZED, VALIDATION
from app.schemas.payment import WebhookPayload, WebhookResponse
from app.services.webhook_service import WebhookService

router = APIRouter(prefix="/payments", tags=["Webhooks"])


@router.post(
    "/webhook",
    response_model=WebhookResponse,
    summary="Payment-provider webhook (idempotent)",
    responses={**UNAUTHORIZED, **NOT_FOUND, **VALIDATION},
)
async def payment_webhook(payload: WebhookPayload, session: DbSession):
    """Idempotent payment-provider callback, authenticated by **HMAC signature** (not a user token).

    - Replays of the same `event_id` return HTTP 200 with `status: "already_processed"`.
    - Concurrent deliveries are serialised with `SELECT ... FOR UPDATE` on the booking row.
    - A state-machine guard means `CONFIRMED` never regresses and `FAILED` / `CANCELLED` are terminal.
    """
    return await WebhookService(session).process(payload)
