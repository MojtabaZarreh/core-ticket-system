import re
from datetime import datetime
from pathlib import Path
from uuid import uuid4

import aiofiles
from fastapi import HTTPException, UploadFile

from core.config import settings

from core.logger import logger


UPLOAD_DIR = Path("uploads")


class FileStorage:
    @staticmethod
    async def save(file: UploadFile) -> Path:
        now = datetime.now()
        date_path = UPLOAD_DIR / str(now.year) / f"{now.month:02d}" / f"{now.day:02d}"
        date_path.mkdir(parents=True, exist_ok=True)

        safe_name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", file.filename or "")
        safe_name = safe_name.encode()[:150].decode(errors="ignore").strip(". ") or "attachment"
        path = date_path / f"{uuid4()}_{safe_name}"
        size = 0
        try:
            async with aiofiles.open(path, "wb") as target:
                while chunk := await file.read(1024 * 1024):
                    size += len(chunk)
                    if size > settings.MAX_UPLOAD_FILE_BYTES:
                        raise HTTPException(status_code=413, detail="Attachment exceeds the allowed size")
                    await target.write(chunk)
        except Exception:
            FileStorage.remove_attachments([{"path": path.as_posix()}])
            raise
        return path

    @staticmethod
    async def save_attachments(files: list[UploadFile]) -> list[dict[str, str]]:
        if len(files) > settings.MAX_UPLOAD_FILES:
            raise HTTPException(status_code=413, detail="Too many attachments")

        attachments = []
        try:
            for file in files:
                path = await FileStorage.save(file)
                attachments.append({"filename": file.filename or path.name, "path": path.as_posix()})
        except Exception:
            FileStorage.remove_attachments(attachments)
            raise
        return attachments

    @staticmethod
    def resolve(path: str) -> Path | None:
        resolved = (UPLOAD_DIR / path).resolve()
        if resolved.is_relative_to(UPLOAD_DIR.resolve()) and resolved.is_file():
            return resolved
        return None

    @staticmethod
    def remove_attachments(attachments: list[dict[str, str]]) -> None:
        for attachment in attachments:
            try:
                Path(attachment["path"]).unlink(missing_ok=True)
            except OSError:
                logger.warning("Could not remove attachment")
