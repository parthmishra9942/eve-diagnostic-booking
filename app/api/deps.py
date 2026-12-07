from typing import Annotated

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_access_token
from app.models import User, UserRole

# Swagger's "Authorize" button uses this: it posts e-mail (as `username`) + password to /auth/token and
# then sends the returned JWT as `Authorization: Bearer <token>`. Programmatic clients can keep using
# POST /auth/login (JSON) and send the same header.
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/v1/auth/token",
    auto_error=False,
    description="Sign in with your **e-mail** as the username. The JWT is attached to every request automatically.",
)

DbSession = Annotated[AsyncSession, Depends(get_db)]


async def get_current_user(
    session: DbSession,
    token: Annotated[str | None, Depends(oauth2_scheme)],
) -> User:
    unauthorized = UnauthorizedError("Not authenticated", headers={"WWW-Authenticate": "Bearer"})
    if token is None:
        raise unauthorized
    try:
        claims = decode_access_token(token)
        user_id = int(claims["sub"])
    except (JWTError, KeyError, ValueError):
        raise UnauthorizedError("Invalid or expired token", headers={"WWW-Authenticate": "Bearer"}) from None
    user = await session.get(User, user_id)
    if user is None or not user.is_active:
        raise unauthorized
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


async def require_staff(user: CurrentUser) -> User:
    if user.role not in (UserRole.STAFF, UserRole.ADMIN):
        raise ForbiddenError("Staff or admin privileges are required")
    return user


StaffUser = Annotated[User, Depends(require_staff)]
