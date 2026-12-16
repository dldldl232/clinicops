"""ClinicOps FastAPI application (Milestone 3 data and operations)."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlmodel import select

from app import __version__
from app.auth import create_access_token, verify_password
from app.changes.router import router as changes_router
from app.deps import CurrentUser, SessionDep, role_value
from app.inventory.router import router as inventory_router
from app.models import User
from app.reports.router import router as reports_router
from app.tickets.router import router as tickets_router

app = FastAPI(
    title="ClinicOps API",
    description=(
        "Fictional university dental school IT support portal. "
        "Synthetic data only — not a clinical system."
    ),
    version=__version__,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(tickets_router)
app.include_router(inventory_router)
app.include_router(changes_router)
app.include_router(reports_router)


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
    user_id: int
    display_name: str


class MeResponse(BaseModel):
    id: int
    username: str
    display_name: str
    role: str
    active: bool


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok", service="clinicops-api", version=__version__)


@app.post("/auth/login", response_model=LoginResponse)
def login(body: LoginRequest, session: SessionDep) -> LoginResponse:
    user = session.exec(select(User).where(User.username == body.username)).first()
    if user is None or not user.active or not verify_password(body.password, user.password_hash):
        from fastapi import HTTPException, status

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )
    role = role_value(user)
    token = create_access_token(subject=user.username, role=role)
    return LoginResponse(
        access_token=token,
        username=user.username,
        role=role,
        user_id=user.id or 0,
        display_name=user.display_name,
    )


@app.get("/auth/me", response_model=MeResponse)
def me(user: CurrentUser) -> MeResponse:
    return MeResponse(
        id=user.id or 0,
        username=user.username,
        display_name=user.display_name,
        role=role_value(user),
        active=user.active,
    )
