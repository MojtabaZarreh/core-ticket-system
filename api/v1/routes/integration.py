from typing import Annotated, Literal, TypeVar

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    Header,
    HTTPException,
    Path,
    Request,
    Response,
    UploadFile,
    status,
)
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse
from pydantic import BaseModel, ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from database.base import get_db
from dependencies.pagination import PageLimit, PageOffset
from dependencies.support_service_auth import get_current_support_service
from models.support_service import SupportService
from models.ticket import Ticket
from repositories.ticket_repository import TicketRepository
from schemas.message import ExternalReplyCreateSchema
from schemas.ticket import (
    ExternalTicketCreateSchema,
    ExternalTicketDetailResponse,
    ExternalTicketMessageResponse,
    TicketCreateResponse,
)
from services.message_service import MessageService
from services.ticket_service import TicketService
from storage.file_storage import FileStorage


router = APIRouter(tags=["integrations"])

Database = Annotated[AsyncSession, Depends(get_db)]
CurrentService = Annotated[SupportService, Depends(get_current_support_service)]
ExternalUserID = Annotated[str, Header(alias="X-External-User-Id", min_length=1, max_length=128)]
MessageContent = Annotated[str | None, Form(min_length=1, max_length=3000)]
Attachments = Annotated[list[UploadFile] | None, File()]


Payload = TypeVar("Payload", bound=BaseModel)


async def _validate_ticket_payload(
    request: Request,
    schema: type[Payload],
    form_data: dict[str, object],
) -> Payload:
    try:
        media_type = request.headers.get("content-type", "").partition(";")[0].strip().lower()
        if media_type == "application/json" or media_type.endswith("+json"):
            return schema.model_validate_json(await request.body())
        return schema.model_validate(form_data)
    except ValidationError as exc:
        raise RequestValidationError(exc.errors(include_input=False, include_context=False)) from exc


@router.post(
    "/tickets",
    response_model=TicketCreateResponse,
    status_code=status.HTTP_201_CREATED,
    openapi_extra={
        "requestBody": {"content": {"application/json": {"schema": ExternalTicketCreateSchema.model_json_schema()}}}
    },
)
async def create_external_ticket(
    request: Request,
    external_user_id: ExternalUserID,
    service: CurrentService,
    db: Database,
    subject: Annotated[str | None, Form(min_length=1, max_length=255)] = None,
    assigned_department_id: Annotated[int | None, Form(gt=0, le=2_147_483_647)] = None,
    content: MessageContent = None,
    priority: Annotated[Literal["low", "medium", "high"], Form()] = "low",
    files: Attachments = None,
) -> Ticket:
    data = await _validate_ticket_payload(
        request, ExternalTicketCreateSchema, {"subject": subject, "content": content, "priority": priority, "assigned_department_id": assigned_department_id}
    )
    return await TicketService.create_external_ticket(
        db=db,
        data=data,
        support_service_id=service.id,
        external_user_id=external_user_id,
        files=files or [],
    )


@router.get("/tickets", response_model=list[TicketCreateResponse])
async def list_external_tickets(
    external_user_id: ExternalUserID,
    service: CurrentService,
    db: Database,
    limit: PageLimit = 50,
    offset: PageOffset = 0,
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


@router.post(
    "/tickets/{ticket_uuid}/messages",
    response_model=ExternalTicketMessageResponse,
    status_code=status.HTTP_201_CREATED,
    openapi_extra={
        "requestBody": {"content": {"application/json": {"schema": ExternalReplyCreateSchema.model_json_schema()}}}
    },
)
async def reply_to_external_ticket(
    ticket_uuid: str,
    request: Request,
    external_user_id: ExternalUserID,
    service: CurrentService,
    db: Database,
    content: MessageContent = None,
    files: Attachments = None,
) -> ExternalTicketMessageResponse:
    data = await _validate_ticket_payload(request, ExternalReplyCreateSchema, {"content": content})
    message = await MessageService.create_external_reply(
        db=db,
        ticket_uuid=ticket_uuid,
        support_service_id=service.id,
        external_user_id=external_user_id,
        content=data.content,
        files=files or [],
    )
    return ExternalTicketMessageResponse.from_message(message, ticket_uuid=ticket_uuid)


@router.head("/tickets/{ticket_uuid}/messages/{message_uuid}/attachments/{attachment_index}", include_in_schema=False)
@router.get("/tickets/{ticket_uuid}/messages/{message_uuid}/attachments/{attachment_index}", response_class=FileResponse)
async def download_external_attachment(
    ticket_uuid: str,
    message_uuid: str,
    attachment_index: Annotated[int, Path(ge=0)],
    external_user_id: ExternalUserID,
    service: CurrentService,
    db: Database,
) -> FileResponse:
    message = await TicketRepository.get_external_ticket_message(
        db=db,
        ticket_uuid=ticket_uuid,
        message_uuid=message_uuid,
        support_service_id=service.id,
        external_user_id=external_user_id,
    )
    attachments = message.attachment_files if message is not None else None
    if not attachments or attachment_index >= len(attachments):
        raise HTTPException(status_code=404, detail="Attachment not found")

    stored_path = attachments[attachment_index].get("path", "")
    if not stored_path.startswith("uploads/"):
        raise HTTPException(status_code=404, detail="Attachment not found")
    file = FileStorage.resolve(stored_path.removeprefix("uploads/"))
    if file is None:
        raise HTTPException(status_code=404, detail="Attachment not found")

    filename = file.name.partition("_")[2] or file.name
    return FileResponse(file, filename=filename, headers={"Cache-Control": "private, no-store"})
