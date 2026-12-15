from fastapi import APIRouter
from .user import router as user_router
from .auth import router as auth_router
from .ticket import router as ticket_router
from .department import router as department_router
from .support_service import router as support_service_router
from .integration import router as integration_router
from .panel import router as panel_router

api_router = APIRouter()

api_router.include_router(auth_router, prefix="/auth", tags=["auth"])
api_router.include_router(support_service_router, prefix="/support-services", tags=["support-services"])
api_router.include_router(user_router, prefix="/users", tags=["users"])
api_router.include_router(ticket_router, prefix="/tickets", tags=["tickets"])
api_router.include_router(department_router, prefix="/departments", tags=["departments"])
api_router.include_router(integration_router, prefix="/integrations")
api_router.include_router(panel_router, prefix="/panel")
