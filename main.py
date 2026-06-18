from fastapi import FastAPI
from api.v1.routes.router import api_router
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="core-ticket-system", version="1.0.0")

app.include_router(api_router, prefix="/api/v1")
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")