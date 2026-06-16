import aiofiles
from uuid import uuid4
from pathlib import Path
from fastapi import UploadFile

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

class FileStorage:
    @staticmethod
    async def save(file: UploadFile) -> str:
        filename = f"{uuid4()}_{file.filename}"
        file_path = UPLOAD_DIR / filename
        
        async with aiofiles.open(file_path, "wb") as f:
            content = await file.read()
            await f.write(content)
            
        return str(file_path)