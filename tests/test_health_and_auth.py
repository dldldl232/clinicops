"""Smoke tests for Milestone 1 skeleton."""

from fastapi.testclient import TestClient

from app.auth import create_access_token, decode_access_token, hash_password, verify_password
from app.main import app
from app.models.enums import UserRole


client = TestClient(app)


def test_health() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "clinicops-api"


def test_password_hash_roundtrip() -> None:
    hashed = hash_password("ClinicOps-Seed-Only-1")
    assert verify_password("ClinicOps-Seed-Only-1", hashed)
    assert not verify_password("wrong", hashed)


def test_jwt_roundtrip() -> None:
    token = create_access_token(subject="admin.sam", role=UserRole.administrator)
    claims = decode_access_token(token)
    assert claims.sub == "admin.sam"
    assert claims.role == UserRole.administrator
