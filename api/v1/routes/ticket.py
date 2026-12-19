from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, UploadFile, File, Form, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession
from database.base import get_db
from dependencies.pagination import PageLimit, PageOffset
from schemas.ticket import TicketCreateSchema, TicketResponseSchema, TicketListSchema, TicketDetailSchema
from services.ticket_service import TicketService
from dependencies.permissions import require_roles
from models.user import Role
from services.message_service import MessageService
from schemas.message import MessageCreateSchema, MessageCreateResponseSchema

router = APIRouter(tags=["tickets"])

@router.post("/", response_model=TicketResponseSchema)
async def create_ticket(
    content: str = Form(..., min_length=1, max_length=3000),
    subject: str = Form(..., min_length=1, max_length=255),
    assigned_department_id: int = Form(..., gt=0, le=2_147_483_647),
    priority: Literal["low", "medium", "high"] = Form(...),
    files: list[UploadFile] = File(default=[]),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_roles(Role.USER))
):
    ticket_data = {
        "content": content,
        "subject": subject,
        "priority": priority,
        "assigned_department_id": assigned_department_id
    }
    ticket_data = TicketCreateSchema.model_validate(ticket_data)
    result = await TicketService.create_ticket(db=db, data=ticket_data, files=files, current_user=current_user)
    return {
        "detail": "Ticket created successfully",
        "data": result
    }
    
@router.get("/", response_model=list[TicketListSchema])
async def get_all_tickets(
    response: Response,
    support_service_id: int | None = Query(default=None, gt=0, le=2_147_483_647),
    limit: PageLimit = 50,
    offset: PageOffset = 0,
    status: Literal["open", "in_progress", "resolved", "closed"] | None = None,
    priority: Literal["low", "medium", "high"] | None = None,
    origin: Literal["native", "external"] | None = None,
    search: str | None = Query(default=None, max_length=255, pattern=r"^[^\x00]*$"),
    assignment: Literal["mine", "assigned", "unassigned"] | None = None,
    created_from: date | None = None,
    created_to: date | None = None,
    sort: Literal["newest", "oldest", "priority", "subject", "status", "low_first", "subject_desc", "status_desc"] = "newest",
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_roles(Role.ADMIN, Role.USER, Role.SUPERUSER)),
):
    tickets, total = await TicketService.get_all_tickets(
        db=db,
        current_user=current_user,
        support_service_id=support_service_id,
        limit=limit,
        offset=offset,
        status=status,
        priority=priority,
        origin=origin,
        search=search,
        assignment=assignment,
        created_from=created_from,
        created_to=created_to,
        sort=sort,
    )
    response.headers["X-Total-Count"] = str(total)
    return tickets


@router.post("/{ticket_uuid}", response_model=MessageCreateResponseSchema)
async def send_message(
    ticket_uuid: str,
    content: str = Form(..., min_length=1, max_length=3000),
    files: list[UploadFile] = File(default=[]),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_roles(Role.USER, Role.ADMIN, Role.SUPERUSER)),
):
    ticket = await TicketService.get_ticket_by_uuid(db=db, ticket_uuid=ticket_uuid, current_user=current_user)
    message_data = MessageCreateSchema(content=content, sender_id=current_user.id)
    result = await MessageService.create_message(
        db=db, data=message_data, files=files, ticket=ticket, current_user=current_user
    )
    return {"detail": "Message sent successfully.", "data": result}


@router.get("/{ticket_uuid}", response_model=TicketDetailSchema)
async def get_ticket_by_uuid(
    ticket_uuid: str,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_roles(Role.ADMIN, Role.USER, Role.SUPERUSER)),
):
    return await TicketService.get_ticket_by_uuid(db=db, ticket_uuid=ticket_uuid, current_user=current_user)


@router.patch("/{ticket_uuid}/close")
async def close_ticket(
    ticket_uuid: str,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_roles(Role.ADMIN, Role.SUPERUSER)),
):
    await TicketService.close_ticket(db=db, ticket_uuid=ticket_uuid, current_user=current_user)
    return {"detail": "Ticket closed successfully"}
