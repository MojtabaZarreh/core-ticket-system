from fastapi import APIRouter

test_router = APIRouter()

@test_router.get("/")
async def read_root():
    return {"message": "Hello World!"}
