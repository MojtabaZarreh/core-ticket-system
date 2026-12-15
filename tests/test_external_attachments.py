from io import BytesIO
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from fastapi import HTTPException, UploadFile

from core.config import settings

from models.ticket import Status
from services.message_service import MessageService
from storage.file_storage import FileStorage


@pytest.mark.asyncio
async def test_reply_removes_external_attachments_when_database_write_fails(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    db = AsyncMock()
    files = [UploadFile(BytesIO(b"reply attachment"), filename="reply.txt")]

    with (
        patch(
            "services.message_service.TicketRepository.get_external_ticket_by_uuid",
            return_value=SimpleNamespace(id=12, status=Status.OPEN),
        ),
        patch(
            "services.message_service.MessageRepository.create_message",
            side_effect=RuntimeError("Could not save reply"),
        ),
        pytest.raises(RuntimeError, match="Could not save reply"),
    ):
        await MessageService.create_external_reply(db, "ticket-uuid", 3, "42", "Reply", files)

    db.rollback.assert_awaited_once()
    db.commit.assert_not_awaited()
    assert not list(tmp_path.rglob("*.txt"))


@pytest.mark.asyncio
async def test_partial_upload_failure_removes_previous_files(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    first = UploadFile(BytesIO(b"attachment one"), filename="first.txt")
    second = UploadFile(BytesIO(b"attachment two"), filename="second.txt")

    with patch.object(second, "read", side_effect=OSError("Upload read failed")):
        with pytest.raises(OSError, match="Upload read failed"):
            await FileStorage.save_attachments([first, second])

    assert not list(tmp_path.rglob("*.txt"))


@pytest.mark.asyncio
async def test_attachment_count_limit_rejects_all_files(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(settings, "MAX_UPLOAD_FILES", 1)
    files = [
        UploadFile(BytesIO(b"first"), filename="first.txt"),
        UploadFile(BytesIO(b"second"), filename="second.txt"),
    ]
    with pytest.raises(HTTPException) as error:
        await FileStorage.save_attachments(files)

    assert error.value.status_code == 413
    assert not list(tmp_path.rglob("*.txt"))


@pytest.mark.asyncio
async def test_oversized_attachment_removes_preceding_files(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(settings, "MAX_UPLOAD_FILE_BYTES", 5)
    files = [
        UploadFile(BytesIO(b"12345"), filename="first.txt"),
        UploadFile(BytesIO(b"123456"), filename="second.txt"),
    ]
    with pytest.raises(HTTPException) as error:
        await FileStorage.save_attachments(files)

    assert error.value.status_code == 413
    assert not list(tmp_path.rglob("*.txt"))
