from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest
from fastapi import BackgroundTasks, HTTPException
from fastapi.security import HTTPAuthorizationCredentials
import core.security as security
from jwt import InvalidTokenError
from unittest.mock import AsyncMock, MagicMock, patch
from core.rate_limit import limit_attempts
from dependencies.auth import get_current_user
from models.user import Role
from repositories.token_repository import TokenRepository
from schemas.auth import UserRegisterSchema
from schemas.user import UserUpdateSchema
from services.auth_service import AuthService, InvalidCredentials


def test_token_with_mock_settings(monkeypatch):
    monkeypatch.setattr(security.settings, "SECRET_KEY", "my_super_secret_key_for_testing_123456789")
    monkeypatch.setattr(security.settings, "ALGORITHM", "HS256")
    monkeypatch.setattr(security.settings, "ACCESS_TOKEN_EXPIRE_MINUTES", 10)

    data = {"id": 1}

    token = security.create_access_token(data)
    decoded = security.decode_access_token(token)

    assert decoded["id"] == 1


def test_password_hashing_and_verification():
    password = "my_secure_password"

    hashed = security.hash_password(password)

    assert hashed != password
    assert security.verify_password(password, hashed) is True
    assert security.verify_password("wrong_password", hashed) is False


def test_create_and_decode_token():
    data = {"id": 1, "sub": "user-uuid-123"}

    token = security.create_access_token(data)
    decoded = security.decode_access_token(token)

    assert decoded["id"] == data["id"]
    assert decoded["sub"] == data["sub"]
    assert "exp" in decoded


def test_invalid_token_decoding():
    fake_token = "invalid.token.value"

    with pytest.raises(InvalidTokenError):
        security.decode_access_token(fake_token)
        
@pytest.mark.asyncio
async def test_login_success():
    hashed_password = security.hash_password("1234")
    mock_user = type("User", (), {
        "id": 1,
        "username": "user-uuid-1234",
        "uuid": "user-uuid-1234",
        "is_active": True,
        "hashed_password": hashed_password
    })

    db = AsyncMock()

    with patch(
        "repositories.user_repository.UserRepository.get_user_by_username",
        new_callable=AsyncMock,
        return_value=mock_user
    ), patch(
        "services.auth_service.verify_password",
        return_value=True
    ), patch(
        "services.auth_service.create_access_token",
        return_value="fake-token",
    ), patch(
        "services.auth_service.create_refresh_token",
        return_value="raw-refresh-token",
    ), patch(
        "services.auth_service.TokenRepository.generate_refresh_token",
        new_callable=AsyncMock,
        return_value=SimpleNamespace(token="stored-digest"),
    ) as store_refresh_token:
        result = await AuthService.login(db, "user-uuid-1234", "1234")

    assert result == {"access_token": "fake-token", "refresh_token": "raw-refresh-token"}
    store_refresh_token.assert_awaited_once_with(db=db, token="raw-refresh-token", user_id=1)


@pytest.mark.asyncio
async def test_public_registration_creates_a_regular_user():
    data = UserRegisterSchema(
        username="customer", full_name="Customer", email="customer@example.test",
        phone="5550100", password="password-for-test",
    )
    db = AsyncMock()
    with (
        patch("services.auth_service.UserRepository.create_user", new_callable=AsyncMock) as create_user,
        patch("services.auth_service.AuthService.send_verify_code", new_callable=AsyncMock),
    ):
        await AuthService.register(db, data, BackgroundTasks())

    assert create_user.await_args.kwargs["data"].role == Role.USER
    assert "role" not in UserRegisterSchema.model_fields
    db.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_inactive_account_cannot_use_an_existing_access_token():
    credentials = HTTPAuthorizationCredentials(
        scheme="Bearer", credentials=security.create_access_token({"sub": "inactive-user"})
    )
    with (
        patch("dependencies.auth.TokenRepository.is_token_blacklisted", new_callable=AsyncMock, return_value=False),
        patch("dependencies.auth.UserRepository.get_user_by_uuid", new_callable=AsyncMock,
              return_value=SimpleNamespace(is_active=False)),
        pytest.raises(HTTPException) as error,
    ):
        await get_current_user(credentials, AsyncMock())
    assert error.value.status_code == 401


@pytest.mark.asyncio
async def test_inactive_account_cannot_rotate_an_existing_refresh_token():
    token = SimpleNamespace(id=1, user_id=2, is_revoked=False, expires_at=datetime.utcnow() + timedelta(days=1))
    db = AsyncMock()
    with (
        patch("services.auth_service.TokenRepository.get_refresh_token", new_callable=AsyncMock, return_value=token),
        patch("services.auth_service.UserRepository.get_user_by_id", new_callable=AsyncMock,
              return_value=SimpleNamespace(is_active=False)),
        pytest.raises(InvalidCredentials),
    ):
        await AuthService.refresh(db, "test-refresh-token")
    db.execute.assert_not_awaited()
    db.commit.assert_not_awaited()


def test_email_verification_is_managed_separately_from_profile_updates():
    assert "is_email_verified" not in UserUpdateSchema.model_fields


@pytest.mark.asyncio
async def test_refresh_token_repository_stores_a_digest():
    db = SimpleNamespace(add=lambda _token: None, flush=AsyncMock())

    stored_token = await TokenRepository.generate_refresh_token(db, token="raw-refresh-token", user_id=1)

    assert stored_token.token == security.hash_refresh_token("raw-refresh-token")
    assert stored_token.token != "raw-refresh-token"


@pytest.mark.asyncio
async def test_rate_limit_rejects_excess_attempts_without_storing_the_identifier():
    pipeline = MagicMock()
    pipeline.execute = AsyncMock(return_value=(6, False))
    with (
        patch("core.rate_limit.redis_client.pipeline") as redis_pipeline,
        pytest.raises(HTTPException) as error,
    ):
        redis_pipeline.return_value.__aenter__.return_value = pipeline
        await limit_attempts("verify_email", "customer@example.test", limit=5, seconds=200)

    assert error.value.status_code == 429
    assert error.value.headers == {"Retry-After": "200"}
    key = pipeline.incr.call_args.args[0]
    assert "customer@example.test" not in key
    pipeline.expire.assert_called_once_with(key, 200, nx=True)
