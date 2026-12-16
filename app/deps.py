"""Shared FastAPI dependencies."""

from __future__ import annotations

from typing import Annotated, Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlmodel import Session, select

from app.auth import decode_access_token
from app.db import get_session
from app.models import User
from app.models.enums import UserRole

bearer_scheme = HTTPBearer(auto_error=False)
SessionDep = Annotated[Session, Depends(get_session)]


def role_value(user: User) -> str:
    return user.role.value if hasattr(user.role, "value") else str(user.role)


def user_role(user: User) -> UserRole:
    return user.role if isinstance(user.role, UserRole) else UserRole(str(user.role))


def get_current_user(
    session: SessionDep,
    credentials: Annotated[
        Optional[HTTPAuthorizationCredentials],
        Depends(bearer_scheme),
    ],
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing bearer token",
        )
    try:
        claims = decode_access_token(credentials.credentials)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        ) from exc
    user = session.exec(select(User).where(User.username == claims.sub)).first()
    if user is None or not user.active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User inactive or not found",
        )
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_staff(user: CurrentUser) -> User:
    if user_role(user) not in (UserRole.it_staff, UserRole.administrator):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="IT staff or administrator role required",
        )
    return user


StaffUser = Annotated[User, Depends(require_staff)]


def require_admin(user: CurrentUser) -> User:
    if user_role(user) != UserRole.administrator:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator role required",
        )
    return user


AdminUser = Annotated[User, Depends(require_admin)]
