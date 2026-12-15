from typing import Annotated
from fastapi import APIRouter, Depends, Header, Query, status, Response
from sqlalchemy.ext.asyncio import AsyncSession
from database.base import get_db
from dependencies.support_service_auth import get_current_support_service
from models.support_service import SupportService
from models.ticket import Ticket
from repositories.ticket_repository import TicketRepository
from schemas.ticket import ExternalTicketCreateSchema, TicketCreateResponse, ExternalTicketDetailResponse, ExternalTicketMessageResponse
from services.ticket_service import TicketService
from services.message_service import MessageService
from schemas.message import ExternalReplyCreateSchema


router = APIRouter(tags=["integrations"])

Database = Annotated[AsyncSession, Depends(get_db)]
CurrentService = Annotated[SupportService, Depends(get_current_support_service)]
ExternalUserID = Annotated[str, Header(alias="X-External-User-Id", min_length=1, max_length=128)]

@router.post("/tickets", response_model=TicketCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_external_ticket(
    data: ExternalTicketCreateSchema,
    external_user_id: ExternalUserID,
    service: CurrentService,
    db: Database,
) -> Ticket:
    return await TicketService.create_external_ticket(
        db=db,
        data=data,
        support_service_id=service.id,
        external_user_id=external_user_id,
    )


@router.get("/tickets", response_model=list[TicketCreateResponse])
async def list_external_tickets(
    external_user_id: ExternalUserID,
    service: CurrentService,
    db: Database,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[Ticket]:
    return await TicketRepository.list_external_tickets(
        db=db,
        support_service_id=service.id,
        external_user_id=external_user_id,
        limit=limit,
        offset=offset,
    )

@router.get("/tickets/{ticket_uuid}", response_model=ExternalTicketDetailResponse)
async def read_external_ticket(
    ticket_uuid: str,
    external_user_id: ExternalUserID,
    service: CurrentService,
    db: Database,
    response: Response,
) -> ExternalTicketDetailResponse:
    ticket = await TicketService.get_external_ticket_detail(
        db=db,
        ticket_uuid=ticket_uuid,
        support_service_id=service.id,
        external_user_id=external_user_id,
    )
    response.headers["Cache-Control"] = "private, no-store"
    return ticket

@router.post("/tickets/{ticket_uuid}/messages",
    response_model=ExternalTicketMessageResponse,
    status_code=status.HTTP_201_CREATED,
)
async def reply_to_external_ticket(
    ticket_uuid: str,
    data: ExternalReplyCreateSchema,
    external_user_id: ExternalUserID,
    service: CurrentService,
    db: Database,
) -> ExternalTicketMessageResponse:
    message = await MessageService.create_external_reply(
        db=db,
        ticket_uuid=ticket_uuid,
        support_service_id=service.id,
        external_user_id=external_user_id,
        content=data.content,
    )

    return ExternalTicketMessageResponse(
        uuid=message.uuid,
        content=message.content,
        sender="customer",
        created_at=message.created_at,
    )