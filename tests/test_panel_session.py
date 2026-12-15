from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from fastapi import HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials

from api.v1.routes.panel import REFRESH_COOKIE, SESSION_PATH, session_response
from dependencies.auth import PANEL_ACCESS_COOKIE, get_access_credentials, require_panel_request
from models.user import Role
from services.auth_service import AuthService, StaffAccessRequired


def request(method="GET", headers=(), scheme="http"):
    return Request({
        "type": "http", "method": method, "path": SESSION_PATH,
        "headers": list(headers), "scheme": scheme, "server": ("example.test", 443),
    })


def test_panel_cookie_mutations_require_panel_header():
    cookie = (b"cookie", f"{PANEL_ACCESS_COOKIE}=panel-token".encode())
    assert get_access_credentials(request(headers=(cookie,)), None).credentials == "panel-token"

    with pytest.raises(HTTPException) as error:
        get_access_credentials(request("PATCH", (cookie,)), None)

    assert error.value.status_code == 403
    from_panel = request("PATCH", (cookie, (b"x-panel-request", b"1"), (b"sec-fetch-site", b"same-origin")))
    assert get_access_credentials(from_panel, None).credentials == "panel-token"


def test_reject_cross_site_panel_requests_even_with_custom_header():
    supplied = request("POST", ((b"x-panel-request", b"1"), (b"sec-fetch-site", b"cross-site")))
    with pytest.raises(HTTPException) as error:
        require_panel_request(supplied)
    assert error.value.status_code == 403


def test_bearer_requests_keep_their_existing_precedence():
    cookie = (b"cookie", f"{PANEL_ACCESS_COOKIE}=panel-token".encode())
    bearer = HTTPAuthorizationCredentials(scheme="Bearer", credentials="integration-token")
    assert get_access_credentials(request("POST", (cookie,)), bearer) is bearer


def test_panel_tokens_are_set_in_http_only_cookies():
    response = session_response(request(scheme="https"), {"access_token": "access", "refresh_token": "refresh"})
    access, refresh = response.headers.getlist("set-cookie")

    assert response.status_code == 204
    assert response.headers["cache-control"] == "no-store"
    assert access.startswith(PANEL_ACCESS_COOKIE + "=")
    assert refresh.startswith(REFRESH_COOKIE + "=")
    assert "Path=/;" in access
    assert f"Path={SESSION_PATH};" in refresh
    assert all("HttpOnly" in value and "samesite=strict" in value.lower() and "Secure" in value for value in (access, refresh))


@pytest.mark.asyncio
async def test_non_staff_login_does_not_create_a_panel_session():
    db = AsyncMock()
    user = SimpleNamespace(role=Role.USER, is_active=True, hashed_password="digest")
    with (
        patch("services.auth_service.UserRepository.get_user_by_username", return_value=user),
        patch("services.auth_service.verify_password", return_value=True),
        patch("services.auth_service.TokenRepository.generate_refresh_token") as create_refresh,
        pytest.raises(StaffAccessRequired),
    ):
        await AuthService.login(db, "customer", "password", staff_only=True)

    create_refresh.assert_not_awaited()
    db.commit.assert_not_awaited()
