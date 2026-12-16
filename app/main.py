"""ClinicOps FastAPI skeleton (Milestone 1)."""

from __future__ import annotations

from typing import Annotated, Optional

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from sqlmodel import Session, select

from app import __version__
from app.auth import create_access_token, decode_access_token, verify_password
from app.db import get_session
from app.models import User

app = FastAPI(
    title="ClinicOps API",
    description=(
        "Fictional university dental school IT support portal. "
        "Synthetic data only — not a clinical system."
    ),
    version=__version__,
)

bearer_scheme = HTTPBearer(auto_error=False)


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    username: str
    role: str


class MeResponse(BaseModel):
    username: str
    display_name: str
    role: str
    active: bool


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok", service="clinicops-api", version=__version__)


@app.post("/auth/login", response_model=LoginResponse)
def login(
    body: LoginRequest,
    session: Annotated[Session, Depends(get_session)],
) -> LoginResponse:
    user = session.exec(select(User).where(User.username == body.username)).first()
    if user is None or not user.active or not verify_password(body.password, user.password_hash):
        # Do not log passwords or distinguish missing vs wrong password in detail.
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )
    role_value = user.role.value if hasattr(user.role, "value") else str(user.role)
    token = create_access_token(subject=user.username, role=role_value)
    return LoginResponse(
        access_token=token,
        username=user.username,
        role=role_value,
    )


def _current_user(
    session: Annotated[Session, Depends(get_session)],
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


@app.get("/auth/me", response_model=MeResponse)
def me(user: Annotated[User, Depends(_current_user)]) -> MeResponse:
    role_value = user.role.value if hasattr(user.role, "value") else str(user.role)
    return MeResponse(
        username=user.username,
        display_name=user.display_name,
        role=role_value,
        active=user.active,
    )
