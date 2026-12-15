from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Response, status
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from database.base import get_db
from dependencies.pagination import PageLimit, PageOffset
from dependencies.permissions import require_roles
from models.support_service import SupportService
from models.user import Role
from schemas.support_service import SupportServiceCreate, SupportServiceResponse
from dependencies.support_service_auth import get_current_support_service, hash_support_service_key
from secrets import token_urlsafe


router = APIRouter(tags=["support-services"])

@router.post("/", response_model=SupportServiceResponse, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_roles(Role.SUPERUSER))])
async def create_support_service(data: SupportServiceCreate, db: AsyncSession = Depends(get_db)):
    stmt = (
        insert(SupportService)
        .values(name=data.name, slug=data.slug, domain=data.domain)
        .on_conflict_do_nothing(index_elements=[SupportService.slug])
        .returning(SupportService)
    )
    service = await db.scalar(stmt)

    if service is None:
        await db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Support service slug already exists",
        )

    await db.commit()
    return service


@router.get("/", response_model=list[SupportServiceResponse], dependencies=[Depends(require_roles(Role.ADMIN, Role.SUPERUSER))])
async def list_support_services(
    response: Response,
    limit: PageLimit = 50,
    offset: PageOffset = 0,
    db: AsyncSession = Depends(get_db),
):
    stmt = select(SupportService).order_by(SupportService.name, SupportService.id).offset(offset).limit(limit)
    services = await db.scalars(stmt)
    total = await db.scalar(select(func.count(SupportService.id)))
    response.headers["X-Total-Count"] = str(total or 0)
    return services.all()

@router.post("/{service_id}/api-key", dependencies=[Depends(require_roles(Role.SUPERUSER))])
async def issue_support_service_key(service_id: Annotated[int, Path(gt=0, le=2_147_483_647)], response: Response, db: AsyncSession = Depends(get_db)) -> dict[str, str]:
    service = await db.get(SupportService, service_id)
    if service is None:
        raise HTTPException(status_code=404, detail="Support service not found")

    api_key = f"svc_{token_urlsafe(32)}"
    service.api_key_hash = hash_support_service_key(api_key)
    await db.commit()

    response.headers["Cache-Control"] = "no-store"
    return {"api_key": api_key}

@router.get("/me", response_model=SupportServiceResponse)
async def read_current_support_service(service: SupportService = Depends(get_current_support_service)) -> SupportService:
    return service
