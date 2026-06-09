import pytest
import core.security as security
from jwt import InvalidTokenError
from unittest.mock import AsyncMock, patch
from services.auth_service import AuthService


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
    ):

        result = await AuthService.login(db, "user-uuid-1234", "1234")
        assert result["access_token"] == "fake-token"