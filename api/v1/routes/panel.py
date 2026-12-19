import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from core.config import settings
from core.rate_limit import limit_login
from core.security import decode_access_token
from database.base import get_db
from dependencies.auth import PANEL_ACCESS_COOKIE, require_panel_request
from dependencies.permissions import require_roles
from models.user import Role, User
from repositories.ticket_repository import TicketRepository
from repositories.token_repository import TokenRepository
from schemas.auth import UserLoginSchema
from schemas.user import UserResponseSchema
from services.auth_service import AuthService, InvalidCredentials, StaffAccessRequired


router = APIRouter(tags=["panel"])
staff_user = require_roles(Role.ADMIN, Role.SUPERUSER)
REFRESH_COOKIE = "ticket_panel_refresh"
SESSION_PATH = "/api/v1/panel/session"


def session_response(request: Request, tokens: dict[str, str] | None = None) -> Response:
    response = Response(status_code=204, headers={"Cache-Control": "no-store"})
    attributes = {
        "httponly": True,
        "secure": settings.PANEL_SECURE_COOKIES or request.url.scheme == "https",
        "samesite": "strict",
    }
    if tokens is None:
        response.delete_cookie(PANEL_ACCESS_COOKIE, path="/", **attributes)
        response.delete_cookie(REFRESH_COOKIE, path=SESSION_PATH, **attributes)
        return response

    response.set_cookie(
        PANEL_ACCESS_COOKIE, tokens["access_token"], max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/", **attributes,
    )
    response.set_cookie(
        REFRESH_COOKIE, tokens["refresh_token"], max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400,
        path=SESSION_PATH, **attributes,
    )
    return response


@router.post("/session", status_code=204, dependencies=[Depends(require_panel_request)])
async def start_session(data: UserLoginSchema, request: Request, db: AsyncSession = Depends(get_db)):
    await limit_login(request, data.username)
    try:
        tokens = await AuthService.login(db, username=data.username, password=data.password, staff_only=True)
    except InvalidCredentials as exc:
        raise HTTPException(status_code=401, detail="Invalid credentials") from exc
    except StaffAccessRequired as exc:
        raise HTTPException(status_code=403, detail="Staff account required") from exc
    return session_response(request, tokens)


@router.get("/session")
async def read_session(response: Response, user: User = Depends(staff_user)):
    response.headers["Cache-Control"] = "no-store"
    return {
        "user": UserResponseSchema.model_validate(user),
        "uploads": {
            "count": settings.MAX_UPLOAD_FILES,
            "file_bytes": settings.MAX_UPLOAD_FILE_BYTES,
            "body_bytes": settings.MAX_REQUEST_BODY_BYTES,
        },
    }


@router.put("/session", status_code=204, dependencies=[Depends(require_panel_request)])
async def refresh_session(request: Request, db: AsyncSession = Depends(get_db)):
    token = request.cookies.get(REFRESH_COOKIE)
    if not token:
        raise HTTPException(status_code=401, detail="Session expired")
    try:
        tokens = await AuthService.refresh(db, refresh_token=token, staff_only=True)
    except (InvalidCredentials, StaffAccessRequired) as exc:
        raise HTTPException(status_code=401, detail="Session expired") from exc
    return session_response(request, tokens)


@router.delete("/session", status_code=204, dependencies=[Depends(require_panel_request)])
async def end_session(request: Request, db: AsyncSession = Depends(get_db)):
    access = request.cookies.get(PANEL_ACCESS_COOKIE)
    if access:
        try:
            payload = decode_access_token(access)
        except jwt.InvalidTokenError:
            pass
        else:
            if jti := payload.get("jti"):
                await AuthService.revoke_access_token(jti=jti, exp=payload["exp"])

    refresh = request.cookies.get(REFRESH_COOKIE)
    if refresh:
        row = await TokenRepository.get_refresh_token(db=db, token=refresh)
        if row is not None:
            await TokenRepository.delete_refresh_token(db=db, token=refresh, user_id=row.user_id)
    return session_response(request)


@router.get("/ticket-summary")
async def ticket_summary(response: Response, db: AsyncSession = Depends(get_db), user: User = Depends(staff_user)):
    response.headers["Cache-Control"] = "no-store"
    return await TicketRepository.count_tickets_by_status(db=db, user=user)


@router.get("/ticket-activity")
async def ticket_activity(response: Response, db: AsyncSession = Depends(get_db), user: User = Depends(staff_user)):
    response.headers["Cache-Control"] = "no-store"
    return await TicketRepository.daily_ticket_counts(db=db, user=user)
