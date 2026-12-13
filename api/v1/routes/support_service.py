from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from database.base import get_db
from dependencies.permissions import require_roles
from models.support_service import SupportService
from models.user import Role
from schemas.support_service import SupportServiceCreate, SupportServiceResponse

router = APIRouter(tags=["support-services"])

@router.post("/", response_model=SupportServiceResponse, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_roles(Role.ADMIN))])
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


@router.get("/", response_model=list[SupportServiceResponse], dependencies=[Depends(require_roles(Role.ADMIN))])
async def list_support_services(db: AsyncSession = Depends(get_db)):
    services = await db.scalars(select(SupportService).order_by(SupportService.name))
    return services.all()