from contextlib import asynccontextmanager
import os

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from .api.cases import router as cases_router
from .api.chat import router as chat_router
from .api.documents import router as documents_router
from .api.health import router as health_router
from .api.legal import router as legal_router
from .api.templates import router as templates_router
from .core.config import settings
from .core.database import init_db

MAX_BYTES = settings.max_upload_bytes


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="LegalLens AI", lifespan=lifespan)

raw_origins = os.getenv("ALLOWED_ORIGINS", "*").strip()
allowed_origins = (
    ["*"]
    if raw_origins == "*"
    else [o.strip() for o in raw_origins.split(",") if o.strip()]
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), camera=()"
    return response


app.include_router(health_router)
app.include_router(documents_router)
app.include_router(legal_router)
app.include_router(chat_router)
app.include_router(templates_router)
app.include_router(cases_router)
