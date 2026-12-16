"""Shared pytest fixtures for API tests against the Compose Postgres."""

from __future__ import annotations

import os

import pytest
from fastapi.testclient import TestClient

# Ensure tests hit the same DB the API uses when run in Compose.
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg2://clinicops:clinicops@db:5432/clinicops",
)
os.environ.setdefault("JWT_SECRET", "clinicops-dev-jwt-secret-not-for-production")
os.environ.setdefault("JWT_ISSUER", "clinicops-local")

from app.main import app  # noqa: E402


SEED_PASSWORD = "ClinicOps-Seed-Only-1"


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


def login(client: TestClient, username: str) -> dict:
    response = client.post(
        "/auth/login",
        json={"username": username, "password": SEED_PASSWORD},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    return {
        "token": body["access_token"],
        "headers": {"Authorization": f"Bearer {body['access_token']}"},
        "user_id": body["user_id"],
        "username": body["username"],
        "role": body["role"],
    }


@pytest.fixture
def requester_a(client: TestClient) -> dict:
    return login(client, "req.alex")


@pytest.fixture
def requester_b(client: TestClient) -> dict:
    return login(client, "req.blake")


@pytest.fixture
def it_staff(client: TestClient) -> dict:
    return login(client, "it.jordan")


@pytest.fixture
def admin(client: TestClient) -> dict:
    return login(client, "admin.sam")


@pytest.fixture
def staff_user_id(it_staff: dict) -> int:
    return it_staff["user_id"]


def create_open_ticket(client: TestClient, headers: dict, *, subject: str = "M2 test ticket") -> dict:
    response = client.post(
        "/tickets",
        headers=headers,
        json={
            "subject": subject,
            "description": "Synthetic pytest ticket — no real PII.",
            "application_id": 1,
            "asset_id": 1,
            "priority": "medium",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()
