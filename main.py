from fastapi import FastAPI
from api.v1.routes.router import api_router

app = FastAPI(title="core-ticket-system", version="1.0.0")

app.include_router(api_router, prefix="/api/v1")