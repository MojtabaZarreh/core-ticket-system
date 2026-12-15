from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from database.base import get_db
from dependencies.permissions import require_roles
from models.user import Role, User
from repositories.ticket_repository import TicketRepository
from storage.file_storage import FileStorage


router = APIRouter(tags=["attachments"])


@router.head("/uploads/{path:path}", include_in_schema=False)
@router.get("/uploads/{path:path}")
async def download_attachment(
    path: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(Role.ADMIN, Role.USER, Role.SUPERUSER)),
):
    if await TicketRepository.can_read_attachment(db=db, path=f"uploads/{path}", user=current_user):
        file = FileStorage.resolve(path)
        if file is not None:
            filename = file.name.partition("_")[2] or file.name
            return FileResponse(file, filename=filename, headers={"Cache-Control": "private, no-store"})
    raise HTTPException(status_code=404, detail="Attachment not found")
