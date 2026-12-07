from typing import Annotated

from fastapi import APIRouter, Depends, Request, status
from fastapi.security import OAuth2PasswordRequestForm

from app.api.deps import CurrentUser, DbSession
from app.api.responses import AUTHED, CONFLICT, RATE_LIMITED, UNAUTHORIZED, VALIDATION
from app.core.config import settings
from app.core.rate_limit import limiter
from app.schemas.user import LoginRequest, TokenResponse, UserCreate, UserRead
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post(
    "/signup",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create an account",
    responses={**CONFLICT, **VALIDATION, **RATE_LIMITED},
)
@limiter.limit(settings.auth_rate_limit)
async def signup(request: Request, data: UserCreate, session: DbSession):
    """Register a new **regular user**. Roles cannot be chosen here (no privilege escalation).

    Passwords need 8+ characters with at least one letter and one digit and are stored as bcrypt hashes.
    """
    return await AuthService(session).signup(data)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Log in (JSON)",
    responses={**UNAUTHORIZED, **VALIDATION, **RATE_LIMITED},
)
@limiter.limit(settings.auth_rate_limit)
async def login(request: Request, data: LoginRequest, session: DbSession):
    """Exchange e-mail + password for a JWT bearer token. Use it as `Authorization: Bearer <token>`."""
    return await AuthService(session).login(data.email, data.password)


@router.post(
    "/token",
    response_model=TokenResponse,
    summary="Log in (OAuth2 form - used by the Authorize button)",
    responses={**UNAUTHORIZED, **VALIDATION, **RATE_LIMITED},
)
@limiter.limit(settings.auth_rate_limit)
async def login_for_swagger(
    request: Request, form: Annotated[OAuth2PasswordRequestForm, Depends()], session: DbSession
):
    """Same as `/auth/login` but form-encoded, so Swagger UI's **Authorize** button works.

    Put your **e-mail in the `username` field**. Leave `client_id` / `client_secret` empty.
    """
    return await AuthService(session).login(form.username, form.password)


@router.get("/me", response_model=UserRead, summary="Current user", responses=UNAUTHORIZED)
async def me(user: CurrentUser):
    """Profile of the authenticated user (handy for checking which role your token carries)."""
    return user
