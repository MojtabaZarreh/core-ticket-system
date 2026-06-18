import aiofiles
from uuid import uuid4
from pathlib import Path
from fastapi import UploadFile
from datetime import datetime

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

class FileStorage:
    @staticmethod
    async def save(file: UploadFile) -> str:
        now = datetime.now()
        date_path = UPLOAD_DIR / str(now.year) / f"{now.month:02d}" / f"{now.day:02d}"
        date_path.mkdir(parents=True, exist_ok=True)
        
        filename = f"{uuid4()}_{file.filename}"
        file_path = date_path / filename
        
        async with aiofiles.open(file_path, "wb") as f:
            content = await file.read()
            await f.write(content)
            
        return file_path