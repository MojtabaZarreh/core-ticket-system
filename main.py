from fastapi import FastAPI
from api.v1.routes.router import api_router
from api.v1.routes.attachment import router as attachment_router
from fastapi.middleware.cors import CORSMiddleware
from middleware.logging_middleware import LoggingMiddleware

app = FastAPI(title="core-ticket-system", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:9002"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(LoggingMiddleware)

app.include_router(api_router, prefix="/api/v1")
app.include_router(attachment_router)
